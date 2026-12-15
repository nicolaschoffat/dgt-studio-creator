# DGT Studio Creator

Describe a training topic, or supply your documents, and get a complete e-learning module
ready to import into **DGT Studio**, the authoring tool of the
[DGTLMS](https://dgtlms.fr/) learning platform.

For trainers, instructional designers and training managers who use DGTLMS.

## What it does

1. Asks only for what is missing: audience, goal, duration, tone.
2. Proposes an outline and waits for your approval.
3. Writes the module: texts, interactive screens (flip cards, accordions, tabs, steps,
   timelines, before/after images), media, and quizzes with feedback.
4. Checks the module with the bundled script.
5. Delivers a `.md` file, or a `.zip` file when there are media.

The module is written in your language.

## Use it

Ask, for example:

- “Create a 10-minute DGT Studio module on fire safety for new employees.”
- “Turn the attached document into a DGT Studio module with a final quiz.”
- « Crée un module DGT Studio de 10 minutes sur l'accueil client. »

Then, in DGT Studio, open **Import** > **AI assistant** and choose the file.

## Requirements and limits

- A DGTLMS platform with DGT Studio is needed to import and play the module.
- The plugin does not connect to your platform: you import the file yourself.
- Review the content before you publish it to learners.

## What it runs, and your data

- One skill, and one Python script with no dependency
  (`skills/dgt-studio-creator/scripts/verifier_module.py`). The script reads the module and
  its media files, reports errors, and writes the `.zip` file you asked for.
- No network access, no account, no credentials, no tracking. The plugin sends nothing to
  DGT Concept. Your conversation stays subject to the terms of the assistant you use.

## En français

Décrivez un sujet, ou fournissez vos documents : vous obtenez un module e-learning complet à
importer dans DGT Studio (menu **Importer** > **Assistant IA**). Le plugin parle votre
langue, ne se connecte pas à votre plateforme et n'envoie aucune donnée à DGT Concept.

## Support

[Contact DGT Concept](https://dgt-concept.com/contact/)
