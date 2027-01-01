# Tekleo

**Free and open-source software for studying with question-and-answer lists.**

Tekleo is an educational desktop application based on OpenTeacher 3.3. It is designed for teachers who want to create and share interactive lessons, and for learners who want to practise, understand and remember material independently.

**Design lessons. Teach students how to learn.**

[Información en español](README.es.md) · [Teacher's guides in nine languages](docs/README.md) · [Releases](https://github.com/nechus/tekleo/releases)

![Tekleo welcome screen](docs/images/tekleo-welcome.png)

## What you can do

- Create lessons with questions, answers, instructions, optional clues and additional information.
- Accept alternative correct answers and create fill-in-the-blank activities.
- Import question-and-answer lists by entering plain text.
- Practise using five study modes: Type, Think, Scrambled, Repeat and Hangman.
- Choose the presentation order, reverse questions and answers, or repeat incorrectly answered items in Smart mode.
- Review lesson history, individual results and study progress.
- Save editable lessons as `.tklo`, open compatible OpenTeacher 3.x lessons and export lists to plain text.
- Print lessons or save them as PDFs.
- Use special-character panels and choose the interface language that suits you.

Tekleo can be used for languages, science, mathematics, geography and other subjects. It is not limited to vocabulary or rote memorisation.

## Getting started

Tekleo 0.9 is developed for Linux, with Debian-based systems such as MX Linux as the initial target. A Windows port is not available yet.

Once the first release is published, download the Debian package from [Releases](https://github.com/nechus/tekleo/releases). Open a terminal in the directory containing the downloaded package and run:

```bash
sudo apt install ./tekleo_0.9_all.deb
```

Use the exact filename of the package you downloaded if it differs. Start Tekleo from your applications menu or by running:

```bash
tekleo
```

The Debian package declares dependencies on Python 3, PyQt5 and python3-enchant.

## Documentation

The illustrated teacher's guide is available in nine languages, each with ten chapters and 40 pages.

[Choose your language and download your guide](docs/README.md).

The translated editions welcome feedback from native speakers and educators. If you notice wording that could be improved, please report the language, page number and suggested correction.

## Building the Debian package

The repository contains the Debian package tree in `packaging/debian/`, including the Python source, translations, assets and packaging metadata.

From the repository root on a Debian-based system:

```bash
mkdir -p release
dpkg-deb --root-owner-group --build packaging/debian release/tekleo_0.9_all.deb
```

The generated package is a build artifact, not part of the source tree. Install it only after reviewing and testing the build.

## Contributing

Feedback from teachers, learners, translators and developers is welcome. Please use [Issues](https://github.com/nechus/tekleo/issues) to report bugs or share suggestions. When reporting a problem, include your operating system, Tekleo version, interface language and steps needed to reproduce it. Do not include private student records or personal study histories.

## Credits and licence

Tekleo 0.9 is a continuation and adaptation of **OpenTeacher 3.3**, developed by Nelson Álvarez Sáez (Chile, 2026).

Thanks to Marten de Vries, Milan Boers, Cas Widdershoven, Roel Huybrechts and all OpenTeacher contributors, translators, artists and community members. The original contributors' credits remain in the source.

Tekleo's program code is distributed under the GNU General Public License, version 3 or later. See [LICENSE](LICENSE). Bundled third-party materials retain their respective licence and copyright notices.

---

**Learning should have no linguistic borders.**
