# ADR-007: Aislamiento de ejecuciones mediante Docker

- **Estado:** Accepted
- **Fecha:** 2026-12-06

## Contexto
La plataforma generará y ejecutará código, instalará dependencias y realizará pruebas. Estas operaciones pueden consumir recursos, modificar archivos o ejecutar acciones no deseadas. Es necesario aislarlas del entorno principal.

## Alternativas consideradas
1. Ejecutar el código generado directamente en el equipo anfitrión.
2. Utilizar entornos virtuales sin aislamiento de sistema operativo.
3. Ejecutar tareas en contenedores Docker con restricciones y recursos controlados.
4. Utilizar máquinas virtuales completas para cada ejecución.

## Decisión
Se utilizará **Docker** como mecanismo de aislamiento para el MVP.

- **ExecutionController** gestiona el ciclo de vida de las ejecuciones.
- **ResourceManager** reserva y controla los recursos disponibles.
- **WorkspaceManager** administra espacios de trabajo aislados por tarea.
- Los contenedores se ejecutan con privilegios mínimos y restricciones de seguridad.
- El acceso de red estará restringido por defecto y se habilitará explícitamente cuando una tarea lo necesite.
- Se aplicarán límites efectivos de CPU, memoria, almacenamiento y tiempo.
- Las imágenes base estarán controladas y versionadas; no se utilizará `latest`.
- Las dependencias de cada proyecto se instalarán dentro de su entorno de ejecución.
- Los resultados y artefactos que deban conservarse se guardarán fuera del contenedor.
- La recuperación y limpieza de espacios de trabajo serán operaciones controladas.

El diseño tendrá en cuenta los recursos del equipo local disponible para el desarrollo inicial (16 GB de RAM), evitando que la concurrencia sature el sistema.

Docker no se considera una garantía absoluta de seguridad. La configuración de los contenedores y los permisos del entorno anfitrión siguen siendo relevantes.

## Justificación
Los contenedores proporcionan un aislamiento práctico y reproducible para el MVP, con menor coste operativo que una máquina virtual completa por tarea. Los límites y políticas reducen el riesgo de consumo excesivo y acceso no autorizado.

## Consecuencias
- La plataforma dependerá de Docker para ejecutar y probar proyectos en el MVP.
- Será necesario administrar imágenes, volúmenes, redes, límites y limpieza.
- La configuración de seguridad deberá revisarse y probarse.
- La solución podrá evolucionar hacia otros mecanismos de ejecución mediante abstracciones si las necesidades lo justifican.
