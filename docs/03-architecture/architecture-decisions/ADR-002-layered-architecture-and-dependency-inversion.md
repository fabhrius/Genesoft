# ADR-002: Arquitectura por capas e inversión de dependencias

- **Estado:** Accepted
- **Fecha:** 2026-12-05

## Contexto
La plataforma debe poder evolucionar y sustituir tecnologías —proveedores LLM, persistencia o mecanismos de ejecución— sin propagar cambios por toda la aplicación. También debe facilitar las pruebas y mantener las reglas del dominio independientes de detalles técnicos.

## Alternativas consideradas
1. Arquitectura sin capas explícitas y con dependencias directas.
2. Arquitectura por capas con dependencias dirigidas hacia el núcleo.
3. Interfaces para prácticamente todas las clases.

## Decisión
Se adopta una arquitectura de cuatro capas:

- **Presentation:** interfaz de consola y entrada/salida con el usuario.
- **Application:** casos de uso y coordinación de operaciones.
- **Domain:** conceptos, reglas y comportamiento del dominio de la plataforma.
- **Infrastructure:** integraciones técnicas, persistencia, proveedores externos y mecanismos de ejecución.

Las dependencias se dirigen hacia las capas interiores:

- Domain no depende de otras capas ni de tecnologías externas.
- Application coordina casos de uso y depende de Domain y de las abstracciones que necesita.
- Infrastructure implementa las abstracciones requeridas por las capas interiores.
- Presentation depende de Application y no accede directamente a Infrastructure.
- Las implementaciones concretas se conectan en el **Composition Root**.

No se crearán interfaces para todas las clases indiscriminadamente. Se introducirán abstracciones cuando exista una frontera tecnológica, una necesidad razonable de sustitución o una ventaja clara para las pruebas.

## Justificación
La estructura protege las reglas de negocio frente a detalles de infraestructura. Evitar abstracciones innecesarias mantiene el diseño proporcionado a las necesidades reales.

## Consecuencias
- Las dependencias técnicas quedan concentradas en Infrastructure y en el Composition Root.
- Los cambios de proveedor o tecnología deberían afectar principalmente a adaptadores e implementaciones.
- Existe un coste inicial de organización y definición de contratos entre capas.

**Principio guía:** la arquitectura debe facilitar la evolución, no imponer complejidad innecesaria.
