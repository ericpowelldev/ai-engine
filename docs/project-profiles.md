# Project profiles

A project can have a profile of its own, the project's profile, in a `.profile/` folder at its root. Any launcher started there lays that profile over the profile it launches. A project can also have a module of its own, and the recommended place for it is a `.module/` folder beside `.profile/`. Both are optional. The engine reads nothing of a project but its `.profile/` and the modules that `.profile/` lists.

## The folders

```
spring-swap/                     the project
├── .profile/                    the project's profile: an ordinary profile folder (`profiles.md`)
│   ├── profile.json
│   └── .local/env.json          this machine's envs, when needed
├── .module/                     the project's own module, when it has one (`modules.md`)
│   ├── module.json
│   └── content/
└── ...                          the project's own files
```

A project's `.profile/.local/` holds paths and secrets of one machine, so keep it out of version control.

`examples/project/` is a filled-in one. When `profile.json` has no `name`, the name is the project folder's name.

`.profile/profile.json` names the project's module by its path, relative to `.profile/`, adds it to the order, and configures the modules it changes:

```json
{
  "name": "spring-swap-plan",
  "modules": { "spring-swap-plan": "../.module" },
  "load_order": ["...", "spring-swap-plan"],
  "configuration": {
    "seed-library": { "options": { "label_style": "swap" } }
  }
}
```

The name `seed-library` is one that the launched profile gives. With `"..."`, the project's profile follows every change of the launched profile's load order. A list without it is the whole order of a session in the project.

## How a launcher picks it up

The launcher looks for `.profile/profile.json` in the folder it starts in, and never in the folders above it. When the engine knows that profile, the launcher lays it over the launched profile and wires the two together. When it does not, the launcher prints one line with the call that adds it, and starts the launched profile alone.

A project's profile is used only once it is known, since a profile names modules whose scripts run in a session. So a project cloned from elsewhere is not used until the architect adds it:

```
python3 "<engine>/engine.py" register <project folder>
```

Creating an atlas adds its profile too (below), and so does `engine.py wire --profile <project folder>/.profile --brand <brand>`.

A project's profile gets no launcher of its own.

## Laid over a launched profile

- The launched profile is its base, and any `extends` in it is ignored.
- Its names, load order, limits, configuration, and envs are laid over those of the launched profile's whole chain, last (`load-order-and-settings.md`, *The order of merging*).
- The session's variable `ENGINE_PROJECT_PROFILE_FOLDER` names its folder.

`engine.py load-order --profile <profile folder> --project-profile <project folder>/.profile` shows the result.

## Where its wired folder is

Nothing is written into the project. The wired folder is in the launched profile's `.local/`, under a key made from the path of the folder that holds `.profile/`:

```
<launched profile>/.local/projects/<project key>/ai/<brand>/
```

So two projects never share a wired folder, even when their profiles have one name, and each pair of a launched profile and a project has a wired folder of its own. An agent that keeps its login in its configuration folder asks for a login once in each wired folder.

## A project with its own engine

A project can carry its own engine, profile, and launchers, all committed with it. Each person who clones the project starts the agent from a launcher in the project folder, on the project's own profile, and no process of the machine is used. The profile here is a launched profile, not a `.profile/`.

```
spring-swap/                     the project
├── engine/                      the engine, as a git submodule
├── process/
│   ├── modules/                 the project's own modules (`modules.md`)
│   └── profiles/spring-swap/    the launched profile (`profiles.md`)
├── launch_<brand>_cli.command   the launchers, written by `create-launchers`
├── launch_<brand>_cli.cmd
└── .gitignore                   holds `**/.local/`
```

From the project folder:

```
git submodule add <engine's repository> engine
mkdir -p process/profiles process/modules
python3 engine/engine.py create-profile --folder process/profiles/spring-swap --name spring-swap
python3 engine/engine.py create-launchers --profile process/profiles/spring-swap --folder .
```

Then commit the submodule, `process/`, the launchers, and `.gitignore`. `setup` is not used, since it changes the machine. `create-profile` also writes a launcher into the engine's own `.local/bin/` and prints a line for the machine's path, which this way of working does not need.

Keep every module that the profile loads, and every profile that it extends, inside the project or the engine, so that another machine has them. Each launcher keeps its line endings on every machine when `.gitattributes` says `*.command text eol=lf` and `*.cmd text eol=crlf`.

### The project's launchers

`create-launchers` wires the profile for each of its brands and writes, for each:

- `launch_<brand>_cli`, which starts the brand's agent in the project folder, with the arguments it was given.
- `launch_<brand>_desktop`, for a brand whose launch facts name a desktop app for the platform (`brands.md`), which starts the app on the wired folder. The app takes the folder only when it was quit completely before.

Each comes as a `.command` file for macOS and Linux and a `.cmd` file for Windows, whatever machine writes them, since a team shares them. The `.command` file of `launch_<brand>_desktop` works on macOS only. They hold paths relative to their own folder only, so the project can sit anywhere, and the engine and the profile must be inside the project folder. A launcher:

1. goes to its own folder.
2. gets the engine with `git submodule update --init` when it is missing.
3. brings the engine to the version that the project records (below), with the first Python that runs.
4. starts the engine with that Python.
5. starts nothing when the profile cannot be wired for the brand, after a line that says why.

Run `create-launchers` again after the engine or the profile moves inside the project, or after the profile's brands change. It writes over its own launchers, leaves any other file of the same name alone, and removes none. Git on Windows records no executable bit, so there it prints the `git update-index --chmod=+x` call for the `.command` files.

### The engine's version

The project's git index records one commit of the engine. After a pull, a clone still has the engine it had before, so a launcher calls `engine.py sync-engine --folder .` before each launch:

- An engine at a version that the project's history recorded, but no longer records, is updated with `git submodule update --init`, forward or back, and one line says so. The same start runs the updated engine.
- An engine at any other version is somebody's own, and stays. One line gives the two calls that end this: `git add` records that version, and `git submodule update --init` drops it. A version that is staged with `git add` stays with no line.
- When git cannot update the engine, as with no network or with local changes in the way, one line says why, and the launch goes on with the engine that is there.

The update needs git, and access to the engine's repository without a question for a name or a password.

Each clone asks its own agent for a login. For an agent that stores the login in its configuration folder, it sits in the profile's `.local/`.

## An atlas

An atlas is a project folder where the records of a project are tracked, with a map that says where each type of record is stored. It is a project whose profile sets the option `project` of the stock module `engine-atlas`, and whose option `records` of that module is the map:

```json
{
  "name": "spring-swap-atlas",
  "modules": { "engine-atlas": "engine:modules/atlas", "spring-swap-atlas": "../.module" },
  "load_order": ["...", "spring-swap-atlas"],
  "configuration": {
    "engine-atlas": {
      "options": {
        "project": "The spring seed swap",
        "records": {
          "assets": {
            "store": "outside",
            "where": "the library's shared photo album",
            "form": "photos of the table layout and the sign sheets"
          }
        }
      }
    }
  }
}
```

The profile has a `load_order` only when the atlas has a module of its own.

An atlas is created with the skill `create-atlas` in a session, or with the module's script:

```
python3 "<engine>/engine.py" run --profile <profile folder> engine:modules/atlas atlas create --folder <folder> --name <name> --project <project> [--module]
```

It writes the atlas's `.profile/` and adds it to the known profiles, and writes a `.module/` only with `--module`. `modules/atlas/README.md` gives the module's options, and `modules/atlas/docs/atlas-script.md` its script.
