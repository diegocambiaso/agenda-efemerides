# Guía para agentes — agenda-efemerides

## Proyecto
Gestor CLI en Python de efemérides respaldado en un archivo JSON local, usando únicamente la librería estándar de Python.

## Estilo
- Escribir funciones pequeñas y claras.
- Usar nombres y mensajes de error en español.

## Pruebas
- Toda funcionalidad nueva debe incluir pruebas unitarias con `unittest` en archivos `test_*.py`.
- Usar archivos temporales (`tempfile`) para no dejar residuos ni alterar datos reales.
- Verificar los cambios ejecutando `python -m unittest discover -v`.

## Seguridad
- No incluir secretos, credenciales ni archivos `.env` en el repositorio.

## Git
- Respetar estrictamente el alcance solicitado en cada tarea.
- No ejecutar `git commit` ni `git push`.
