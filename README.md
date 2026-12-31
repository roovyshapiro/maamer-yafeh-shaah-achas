# Maamer Project: Yafeh Sha'ah Achas

A website for learning the Mitteler Rebbe's maamar *Yafeh Sha'ah Achas*, following a series of classes by Rabbi YY Jacobson on [TheYeshiva.net](https://www.theyeshiva.net/).

**Open the site: https://roovyshapiro.github.io/maamer-yafeh-shaah-achas/**

It has:

- an introduction to the whole maamar, with diagrams and a short description of each class
- the full maamar in Hebrew with nekudos and in English
- a page for each class, with each passage of the maamar followed by its explanation, summarized from the class, and the sources quoted
- links from the sources to [Sefaria](https://www.sefaria.org/), with a preview of the text on a computer
- the recording of each class, to watch or listen to
- a PDF of each write-up, to download and print, and one PDF of everything
- a scan of the original printed maamar, to check the text against

## AI DISCLAIMER

The Hebrew text of the maamar, the nekudos, the English translation, the introduction and the class summaries were made with the help of AI. Sources were found through [bereishes.com](https://bereishes.com/), [chabad.ai](https://chabad.ai/), [Sefaria](https://www.sefaria.org/), [chabad.org](https://www.chabad.org/) and [chabadlibrary.org](https://chabadlibrary.org/). There may be mistakes, so please check everything here against the original printed maamar, the sources and the classes themselves before relying on it or quoting it.

## Draft for review

This is not an official production of TheYeshiva.net. Rabbi YY Jacobson has not yet reviewed it or authorized it to be shared publicly.

## Comments, suggestions and mistakes

Press the round lightbulb button at the right side of any page of the site, or [open an issue](https://github.com/roovyshapiro/maamer-yafeh-shaah-achas/issues/new) here.

## How it is built

`py build.py` reads `content/`, `introduction.py` (the words and drawings of the introduction), `pdfs/`, `assets/`, `yafeh-shaah-achas-classes.json` and `sefaria-links.json`, and writes the website to `docs/`. It needs Python 3.12 or newer and `pypdf` (`py -m pip install pypdf`), which joins the PDFs into one. When the text of that PDF's cover changes, it also needs Chrome or Edge to make the cover again. Files in `docs/` are generated, so don't edit them by hand.

`sefaria-links.json` lists every source as it is written on the site, with its Sefaria address. An empty list means the source stays plain text. A preview is loaded from Sefaria only when someone points at a link or reaches it with the keyboard.

The fonts are EB Garamond (SIL Open Font License) and Frank Ruehl CLM (GNU General Public License, version 2). Their licenses are in `assets/fonts/`.
