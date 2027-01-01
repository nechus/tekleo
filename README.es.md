# Tekleo

**Software libre para estudiar con listas de preguntas y respuestas.**

Tekleo es una aplicación educativa de escritorio basada en OpenTeacher 3.3. Está destinada a docentes que desean crear y compartir lecciones interactivas y a estudiantes que quieren practicar, comprender y aprender con autonomía.

**Diseña lecciones. Enseña a aprender.**

[English](README.md) · [Manuales en nueve idiomas](docs/README.md) · [Versiones](https://github.com/nechus/tekleo/releases)

![Pantalla de bienvenida de Tekleo](docs/images/tekleo-welcome.png)

## ¿Qué puedes hacer con Tekleo?

- Crear lecciones con preguntas, respuestas, instrucciones, pistas e información adicional.
- Admitir respuestas alternativas y crear ejercicios para completar enunciados.
- Crear listas de preguntas y respuestas ingresando texto plano.
- Practicar mediante cinco modalidades: Escribir, Pensar, Letras desordenadas, Repetir y Ahorcado.
- Elegir el orden de presentación, intercambiar preguntas y respuestas o reforzar los errores en el modo inteligente.
- Consultar el historial de la lección y los resultados del aprendizaje.
- Guardar lecciones editables en `.tklo`, abrir lecciones compatibles de OpenTeacher 3.x y exportar listas a texto plano.
- Imprimir lecciones o guardarlas como PDF.
- Usar paneles de caracteres especiales y elegir el idioma de la interfaz.

Tekleo sirve para idiomas, ciencias, matemática, geografía y otras asignaturas. No se limita al aprendizaje de vocabulario ni a la memorización.

## Primeros pasos

Tekleo 0.9 se desarrolla para Linux, inicialmente para distribuciones basadas en Debian, como MX Linux. Todavía no existe una versión para Windows.

Una vez publicada la primera versión, descarga el paquete desde [Releases](https://github.com/nechus/tekleo/releases). Abre una terminal en la carpeta donde se encuentra el archivo y ejecuta:

```bash
sudo apt install ./tekleo_0.9_all.deb
```

Si el nombre del archivo descargado es diferente, utiliza ese nombre exacto. Abre Tekleo desde el menú de aplicaciones o ejecuta:

```bash
tekleo
```

El paquete declara como dependencias Python 3, PyQt5 y python3-enchant.

## Documentación

La guía ilustrada para docentes está disponible en nueve idiomas, con diez capítulos y 40 páginas en cada versión.

[Elige tu idioma y descarga el manual](docs/README.md).

Agradecemos especialmente las sugerencias de hablantes nativos y docentes para mejorar las traducciones. Si encuentras un texto que podría mejorarse, indica el idioma, la página y tu propuesta.

## Construir el paquete de Debian

El árbol de construcción está en `packaging/debian/` e incluye el código Python, las traducciones, los recursos y los metadatos del paquete.

Desde la raíz del repositorio en un sistema basado en Debian:

```bash
mkdir -p release
dpkg-deb --root-owner-group --build packaging/debian release/tekleo_0.9_all.deb
```

El paquete generado es un producto de la compilación, no parte del código fuente. Instálalo solo después de revisar y probar la construcción.

## Colabora

Recibimos comentarios de docentes, estudiantes, traductores y desarrolladores. Utiliza [Issues](https://github.com/nechus/tekleo/issues) para comunicar errores o sugerencias. Si informas de un problema, incluye el sistema operativo, la versión de Tekleo, el idioma de la interfaz y los pasos necesarios para reproducirlo. No compartas datos privados de alumnos ni historiales personales de estudio.

## Créditos y licencia

Tekleo 0.9 es una continuación y adaptación de **OpenTeacher 3.3**, desarrollada por Nelson Álvarez Sáez (Chile, 2026).

Gracias a Marten de Vries, Milan Boers, Cas Widdershoven, Roel Huybrechts y a todos los colaboradores, traductores, artistas e integrantes de la comunidad de OpenTeacher. Sus créditos se conservan en el código.

El código de Tekleo se distribuye bajo la Licencia Pública General de GNU, versión 3 o posterior. Consulta [LICENSE](LICENSE). Los materiales de terceros conservan los avisos de licencia y derechos correspondientes.

---

**El aprendizaje no debería tener fronteras lingüísticas.**
