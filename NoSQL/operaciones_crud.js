use vigilancia_salud;

// 1. CREATE: Insertar un caso nuevo con estructura flexible
db.casos_epidemiologicos.insertOne({
  departamento: "LIMA",
  provincia: "LIMA",
  distrito: "SAN JUAN DE LURIGANCHO",
  enfermedad: "INFECCION RESPIRATORIA AGUDA",
  ano: 2026,
  semana: 46,
  edad: 32,
  sexo: "F",
  sintomas_reportados: ["tos seca", "fiebre", "dolor de garganta"],
  requiere_hospitalizacion: false
});

// 2. READ: Consultar registros de dengue en HUANUCO
db.casos_epidemiologicos.find({ 
  departamento: "HUANUCO", 
  enfermedad: "DENGUE SIN SIGNOS DE ALARMA" 
}).limit(3);

// 3. UPDATE: Agregar seguimiento médico al registro insertado
db.casos_epidemiologicos.updateOne(
  { distrito: "SAN JUAN DE LURIGANCHO", ano: 2026 },
  { $set: { seguimiento_medico: "Paciente estable, tratamiento ambulatorio" } }
);

// 4. DELETE: Eliminar el registro de prueba
db.casos_epidemiologicos.deleteOne({ 
  distrito: "SAN JUAN DE LURIGANCHO", 
  ano: 2026 
});