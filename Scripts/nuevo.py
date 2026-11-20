import logging
import pandas as pd
from sqlalchemy import create_engine, text

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler("etl_dw_desde_staging.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

SERVER = "localhost"
SRC_DB = "DataSalud_DIRESA"
DW_DB = "DW_DataSalud_LaLibertad"

engine_src = create_engine(
    f"mssql+pyodbc://@{SERVER}/{SRC_DB}?driver=ODBC+Driver+17+for+SQL+Server&trusted_connection=yes",
    fast_executemany=True
)
engine_dw = create_engine(
    f"mssql+pyodbc://@{SERVER}/{DW_DB}?driver=ODBC+Driver+17+for+SQL+Server&trusted_connection=yes",
    fast_executemany=True
)


def log_etl(fuente: str, paso: str, registros: int, estado: str, detalle: str):
    logging.info(f"[{fuente}] {paso} | {estado} | {registros} | {detalle}")
    sql = text("""
        INSERT INTO Etl_Execution_Log (fuente, paso_etl, registros, estado, detalle)
        VALUES (:fuente, :paso, :registros, :estado, :detalle)
    """)
    with engine_dw.begin() as conn:
        conn.execute(sql, {
            "fuente": fuente,
            "paso": paso,
            "registros": int(registros),
            "estado": estado,
            "detalle": detalle[:500]
        })


def edad_a_anios(edad, tipo_edad):
    if pd.isna(edad):
        return None
    try:
        val = float(edad)
    except (ValueError, TypeError):
        return None
    tipo = str(tipo_edad or "").strip().upper()
    if tipo == "M":
        anios = val / 12.0
    elif tipo == "D":
        anios = val / 365.0
    else:
        anios = val

    if pd.isna(anios) or anios < 0 or anios > 120:
        return None
    return round(anios, 2)

def grupo_etario_desde_anios(anios):
    if pd.isna(anios):
        return "NO ESPECIFICADO"
    if anios <= 5:
        return "PRIMERA INFANCIA (0-5)"
    if anios <= 11:
        return "NINEZ (6-11)"
    if anios <= 17:
        return "ADOLESCENCIA (12-17)"
    if anios <= 29:
        return "JOVEN (18-29)"
    if anios <= 59:
        return "ADULTO (30-59)"
    return "ADULTO MAYOR (60+)"


def nivel_riesgo_perfil(anios, hosp=0, defunc=0):
    if (hosp and hosp > 0) or (defunc and defunc > 0):
        return "ALTO"
    if pd.notna(anios) and (anios <= 5 or anios >= 60):
        return "ALTO"
    return "MODERADO"


def transformar_dengue(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [c.strip().lower() for c in df.columns]

    for c in ["departamento", "provincia", "distrito", "localidad", "enfermedad", "diagnostic", "tipo_dx", "diresa", "sexo", "tipo_edad"]:
        if c in df.columns:
            df[c] = df[c].astype(str).str.strip().str.upper()
            df.loc[df[c].isin(["NAN", "NONE", "NAT", ""]), c] = None

    df["ubigeo"] = df["ubigeo"].astype(str).str.replace(".0", "", regex=False).str.strip().str.zfill(6)
    df["ano"] = pd.to_numeric(df.get("ano"), errors="coerce").fillna(0).astype(int)
    df["semana_epidemiologica"] = pd.to_numeric(df.get("semana"), errors="coerce").fillna(0).astype(int)
    df["edad_anios"] = [edad_a_anios(e, t) for e, t in zip(df.get("edad", [None]*len(df)), df.get("tipo_edad", [None]*len(df)))]
    df["grupo_etario"] = df["edad_anios"].apply(grupo_etario_desde_anios)
    df["sexo"] = df["sexo"].fillna("NO ESPECIFICADO")
    df["localidad"] = df["localidad"].fillna("NO ESPECIFICADO")
    df["diresa_subreg"] = df["diresa"].fillna("NO ESPECIFICADO")
    df["codigo_cie10"] = df["diagnostic"].fillna("SIN_CIE10")
    df["enfermedad"] = df["enfermedad"].fillna("DENGUE")
    df["tipo_dx"] = df["tipo_dx"].fillna("NO ESPECIFICADO")
    df["grupo_epidemiologico"] = "DENGUE"
    df["casos_reportados"] = 1
    df["hospitalizados"] = 0
    df["defunciones"] = 0
    df["nivel_riesgo"] = df["edad_anios"].apply(lambda x: nivel_riesgo_perfil(x, 0, 0))
    return df.drop_duplicates()


def transformar_ira(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [c.strip().lower() for c in df.columns]

    for c in ["departamento", "provincia", "distrito", "sub_reg_nt"]:
        if c in df.columns:
            df[c] = df[c].astype(str).str.strip().str.upper()
            df.loc[df[c].isin(["NAN", "NONE", "NAT", ""]), c] = None

    df["ubigeo"] = df["ubigeo"].astype(str).str.replace(".0", "", regex=False).str.strip().str.zfill(6)
    df["ano"] = pd.to_numeric(df.get("ano"), errors="coerce").fillna(0).astype(int)
    df["semana_epidemiologica"] = pd.to_numeric(df.get("semana"), errors="coerce").fillna(0).astype(int)

    metric_cols = [
        ("ira_no_neumonia", "IRA NO NEUMONIA (<5A)", "PRIMERA INFANCIA (0-5)", "casos_reportados"),
        ("neumonias_men5", "NEUMONIA (<5A)", "PRIMERA INFANCIA (0-5)", "casos_reportados"),
        ("neumonias_60mas", "NEUMONIA (60+A)", "ADULTO MAYOR (60+)", "casos_reportados"),
        ("hospitalizados_men5", "HOSPITALIZACION NEUMONIA (<5A)", "PRIMERA INFANCIA (0-5)", "hospitalizados"),
        ("hospitalizados_60mas", "HOSPITALIZACION NEUMONIA (60+A)", "ADULTO MAYOR (60+)", "hospitalizados"),
        ("defunciones_men5", "DEFUNCION NEUMONIA (<5A)", "PRIMERA INFANCIA (0-5)", "defunciones"),
        ("defunciones_60mas", "DEFUNCION NEUMONIA (60+A)", "ADULTO MAYOR (60+)", "defunciones"),
    ]

    filas = []
    for col_csv, nombre_enf, grp_etario, destino_medida in metric_cols:
        if col_csv in df.columns:
            valores = pd.to_numeric(df[col_csv], errors="coerce").fillna(0).astype(int)
            mask = valores > 0
            if mask.any():
                sub = df.loc[mask].copy()
                sub["enfermedad"] = nombre_enf
                sub["codigo_cie10"] = "IRA_AGG"
                sub["tipo_dx"] = "NOTIFICADO"
                sub["grupo_epidemiologico"] = "IRA"
                sub["localidad"] = "NO ESPECIFICADO"
                sub["diresa_subreg"] = sub["sub_reg_nt"].fillna("NO ESPECIFICADO")
                sub["sexo"] = "NO ESPECIFICADO"
                sub["edad_anios"] = None
                sub["grupo_etario"] = grp_etario
                sub["casos_reportados"] = valores.loc[mask] if destino_medida == "casos_reportados" else 0
                sub["hospitalizados"] = valores.loc[mask] if destino_medida == "hospitalizados" else 0
                sub["defunciones"] = valores.loc[mask] if destino_medida == "defunciones" else 0
                sub["nivel_riesgo"] = "ALTO" if destino_medida in ("hospitalizados", "defunciones") or "60" in grp_etario or "<5" in grp_etario else "MODERADO"
                filas.append(sub)

    if not filas:
        return pd.DataFrame()
    return pd.concat(filas, ignore_index=True).drop_duplicates()


def cargar_dw(df_all: pd.DataFrame):
    dim_t = df_all[["ano", "semana_epidemiologica"]].drop_duplicates()
    with engine_dw.begin() as conn:
        for _, r in dim_t.iterrows():
            conn.execute(text("""
                IF NOT EXISTS (SELECT 1 FROM Dim_Tiempo WHERE anio = :ano AND semana_epidemiologica = :sem)
                INSERT INTO Dim_Tiempo (anio, semana_epidemiologica) VALUES (:ano, :sem)
            """), {"ano": int(r["ano"]), "sem": int(r["semana_epidemiologica"])})
    log_etl("DW_DIM_TIEMPO", "LOAD", len(dim_t), "OK", "Dim_Tiempo cargada")

    dim_u = df_all[["ubigeo", "departamento", "provincia", "distrito", "localidad", "diresa_subreg"]].fillna("NO ESPECIFICADO").drop_duplicates()
    with engine_dw.begin() as conn:
        for _, r in dim_u.iterrows():
            conn.execute(text("""
                IF NOT EXISTS (
                    SELECT 1 FROM Dim_Ubicacion
                    WHERE ubigeo = :ubigeo AND distrito = :distrito AND localidad = :localidad AND diresa_subreg = :diresa
                )
                INSERT INTO Dim_Ubicacion (ubigeo, departamento, provincia, distrito, localidad, diresa_subreg)
                VALUES (:ubigeo, :dep, :prov, :distrito, :localidad, :diresa)
            """), {
                "ubigeo": str(r["ubigeo"])[:6],
                "dep": str(r["departamento"])[:100],
                "prov": str(r["provincia"])[:100],
                "distrito": str(r["distrito"])[:100],
                "localidad": str(r["localidad"])[:150],
                "diresa": str(r["diresa_subreg"])[:100],
            })
    log_etl("DW_DIM_UBICACION", "LOAD", len(dim_u), "OK", "Dim_Ubicacion cargada")

    dim_e = df_all[["codigo_cie10", "enfermedad", "grupo_epidemiologico", "tipo_dx"]].fillna("NO ESPECIFICADO").drop_duplicates()
    with engine_dw.begin() as conn:
        for _, r in dim_e.iterrows():
            conn.execute(text("""
                IF NOT EXISTS (
                    SELECT 1 FROM Dim_Enfermedad
                    WHERE codigo_cie10 = :cie AND enfermedad = :enf AND grupo_epidemiologico = :grp AND tipo_diagnostico = :tdx
                )
                INSERT INTO Dim_Enfermedad (codigo_cie10, enfermedad, grupo_epidemiologico, tipo_diagnostico)
                VALUES (:cie, :enf, :grp, :tdx)
            """), {
                "cie": str(r["codigo_cie10"])[:20],
                "enf": str(r["enfermedad"])[:150],
                "grp": str(r["grupo_epidemiologico"])[:30],
                "tdx": str(r["tipo_dx"])[:30],
            })
    log_etl("DW_DIM_ENFERMEDAD", "LOAD", len(dim_e), "OK", "Dim_Enfermedad cargada")

    dim_p = df_all[["sexo", "edad_anios", "grupo_etario", "nivel_riesgo"]].drop_duplicates()
    with engine_dw.begin() as conn:
        for _, r in dim_p.iterrows():
            edad_val = None if pd.isna(r["edad_anios"]) else float(r["edad_anios"])
            conn.execute(text("""
                IF NOT EXISTS (
                    SELECT 1 FROM Dim_Paciente_Perfil
                    WHERE sexo = :sexo
                      AND ((edad_anios IS NULL AND :edad IS NULL) OR edad_anios = :edad)
                      AND grupo_etario = :grp
                      AND nivel_riesgo = :riesgo
                )
                INSERT INTO Dim_Paciente_Perfil (sexo, edad_anios, grupo_etario, nivel_riesgo)
                VALUES (:sexo, :edad, :grp, :riesgo)
            """), {
                "sexo": str(r["sexo"])[:20],
                "edad": edad_val,
                "grp": str(r["grupo_etario"])[:35],
                "riesgo": str(r["nivel_riesgo"])[:25],
            })
    log_etl("DW_DIM_PERFIL", "LOAD", len(dim_p), "OK", "Dim_Paciente_Perfil cargada")

    mapa_t = pd.read_sql("SELECT sk_tiempo, anio AS ano, semana_epidemiologica FROM Dim_Tiempo", engine_dw)
    mapa_u = pd.read_sql("SELECT sk_ubicacion, ubigeo, distrito, localidad, diresa_subreg FROM Dim_Ubicacion", engine_dw)
    mapa_e = pd.read_sql("SELECT sk_enfermedad, codigo_cie10, enfermedad, grupo_epidemiologico, tipo_diagnostico AS tipo_dx FROM Dim_Enfermedad", engine_dw)
    mapa_p = pd.read_sql("SELECT sk_perfil, sexo, edad_anios, grupo_etario, nivel_riesgo FROM Dim_Paciente_Perfil", engine_dw)

    df_fact = df_all.copy()
    df_fact["departamento"] = df_fact["departamento"].fillna("NO ESPECIFICADO")
    df_fact["provincia"] = df_fact["provincia"].fillna("NO ESPECIFICADO")
    df_fact["distrito"] = df_fact["distrito"].fillna("NO ESPECIFICADO")
    df_fact["edad_anios"] = pd.to_numeric(df_fact["edad_anios"], errors="coerce").round(2)
    mapa_p["edad_anios"] = pd.to_numeric(mapa_p["edad_anios"], errors="coerce").round(2)

    df_fact = df_fact.merge(mapa_t, on=["ano", "semana_epidemiologica"], how="left")
    df_fact = df_fact.merge(mapa_u, on=["ubigeo", "distrito", "localidad", "diresa_subreg"], how="left")
    df_fact = df_fact.merge(mapa_e, on=["codigo_cie10", "enfermedad", "grupo_epidemiologico", "tipo_dx"], how="left")
    df_fact = df_fact.merge(mapa_p, on=["sexo", "edad_anios", "grupo_etario", "nivel_riesgo"], how="left")

    hechos_final = df_fact[[
        "sk_tiempo", "sk_ubicacion", "sk_enfermedad", "sk_perfil",
        "casos_reportados", "hospitalizados", "defunciones"
    ]].dropna(subset=["sk_tiempo", "sk_ubicacion", "sk_enfermedad", "sk_perfil"])

    hechos_final.to_sql("Fact_Vigilancia_Epidemiologica", engine_dw, if_exists="append", index=False, chunksize=25000)
    log_etl("DW_FACT_VIGILANCIA", "LOAD", len(hechos_final), "OK", "Fact_Vigilancia_Epidemiologica cargada")


def run_etl_staging():
    try:
        df_d_raw = pd.read_sql("SELECT * FROM dbo.stg_vigilancia_dengue", engine_src)
        log_etl("STG_DENGUE", "EXTRACT", len(df_d_raw), "OK", "Extraído desde DataSalud_DIRESA.dbo.stg_vigilancia_dengue")

        df_i_raw = pd.read_sql("SELECT * FROM dbo.stg_vigilancia_ira", engine_src)
        log_etl("STG_IRA", "EXTRACT", len(df_i_raw), "OK", "Extraído desde DataSalud_DIRESA.dbo.stg_vigilancia_ira")

        df_d_norm = transformar_dengue(df_d_raw)
        df_i_norm = transformar_ira(df_i_raw)
        df_total = pd.concat([df_d_norm, df_i_norm], ignore_index=True)
        log_etl("ETL_TRANSFORM", "TRANSFORM", len(df_total), "OK", "Limpieza, normalización y enriquecimiento completados")

        cargar_dw(df_total)
        log_etl("ETL_PIPELINE", "FINISH", len(df_total), "OK", "Carga completa hacia DW_DataSalud_LaLibertad")
    except Exception as ex:
        log_etl("ETL_PIPELINE", "ERROR", 0, "FAIL", str(ex))
        raise


if __name__ == "__main__":
    run_etl_staging()