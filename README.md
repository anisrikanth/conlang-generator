# Universal Conlang Generator

A Streamlit app for generating constructed languages by mutating the grammar of real sentences.

The app takes a sentence in a supported language, extracts a simplified grammatical structure, and mutates that structure toward a target similarity score. It then generates a conlang sentence with a selectable vocabulary styles.

## What it does

Universal Conlang Generator lets you:

- Enter a sentence in one of several supported languages
- Parse the sentence into a simplified grammatical structure
- Generate a new conlang grammar by mutating the source structure
- Control how similar the generated grammar should be to the original sentence
- Choose a vocabulary flavor such as Creole, Islander, Nordic, or Alien/Slang
- View a syntax alignment between the original sentence and generated conlang
- Save generated grammar presets and test other sentences against them
- Generate rough pronunciation audio for complete conlang outputs

## Supported input languages

- English
- Spanish
- French
- German
- Mandarin
- Japanese
- Russian

Each language is parsed using a spaCy language model.

## How it works

1. **Parse the sentence**

The input sentence is processed with spaCy. Every word is assigned a simplified grammatical role (subject, verb, object, adjective, adverb, determiner, preposition, auxiliary, or conjunction)

2. **Generate conlang vocabulary**

Each source word is transformed into a conlang word, with selectable styles.
   
The following styles are currently supported:

- **Creole** changes words toward English-based creole-like forms
- **Islander** restricts sounds toward simpler vowel-heavy forms
- **Nordic** adds harsher spelling patterns and umlauts
- **Alien/Slang** generates more random-looking words

4. **Mutate the grammar**

The app mutates the original grammatical structure by swapping, inserting, or deleting grammatical tags. It searches for a generated structure close to the user-selected target similarity score.

5. **Align the structures**

The original grammar and generated grammar are compared with a Needleman-Wunsch-style sequence alignment algorithm. This produces a visual match score showing how similar the generated grammar is to the original.

## Example

Input:

```txt
The quick cat eats the fish
```

Output (60% grammatical similarity to English):
```txt
"Kuikk kat eats na di di ko fish"
```
