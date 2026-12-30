# Recipes

A cookbook that writes itself. Send a link, a photo of a page or just the name of a dish, and the recipe appears with amounts for one portion. Choose how many portions you want to cook and you get a shopping list. A web app made for the phone. The interface and the recipes are in Czech.

![Recipes with photos, and a recipe for two portions](screenshot.webp)

*Photos in the picture: Foodiesfeed, CC0.*

## What it does

- **Chat** that adds, changes and deletes recipes, from text, a link or up to 4 photos. With a button to undo.
- **Portions.** Amounts in the ingredients and in the steps change with them.
- **Shopping list** of everything you want to cook, added up and sorted by aisle. Mark what you have at home and send the rest to the [todo](https://github.com/kotenjan/todo) app.
- **Photos.** The app looks for a photo of the dish at [Foodiesfeed](https://www.foodiesfeed.com), [TheMealDB](https://www.themealdb.com) and [Wikimedia Commons](https://commons.wikimedia.org), and Claude picks the one that fits best. The source is shown under the recipe.

## How it works

A Python program without any packages starts Claude Code without a screen (`claude -p`). Claude returns a list of changes in a fixed format; the app checks them and applies them to `recipes.json`. Its only tool is reading a web page, and it gets that one only when the message contains a link.

## What you need

- Python 3.12 or newer. The app needs no packages.
- [Claude Code](https://code.claude.com/docs) on the same computer, logged in with `claude auth login`. The app uses up the limits of your Claude plan.
- For sending the shopping list: the [todo](https://github.com/kotenjan/todo) app on the same computer. The list goes to its group `Nákup`.

## Run it

```sh
git clone https://github.com/kotenjan/recipes
cd recipes
python3 app.py
```

The app then listens at `http://127.0.0.1:8770`, only for the computer it runs on. **It has no login of its own:** whoever reaches it can read and change everything in it. To use it on a phone, put a reverse proxy with HTTPS and a login in front of it, open it there and add it to the Home Screen.

## Settings

| Variable | Meaning |
|---|---|
| `TODO_URL` | Optional: the address at which you open the todo app. After the shopping list is sent, a link leads there. |

## Where your data is

Next to the app: `recipes.json`, `photos/` and `chat.json` (the last 200 messages). Git ignores all of them, so the cookbook starts empty.

## Tests

```sh
for t in test_*.py; do python3 "$t" || break; done
```

They need no network, no Claude and no account.

## Sister apps

[calendar-chat](https://github.com/kotenjan/calendar-chat) · [todo](https://github.com/kotenjan/todo) · [finance](https://github.com/kotenjan/finance) · [recipes](https://github.com/kotenjan/recipes) · [rohlik](https://github.com/kotenjan/rohlik) · [terminal](https://github.com/kotenjan/terminal)
