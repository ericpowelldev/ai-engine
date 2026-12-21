# Project profiles

A project can have a profile of its own, the project's profile, in a `.profile/` folder at its root. Any launcher started in the project lays that profile over the profile it launches. A project can also have a module of its own, and the recommended place for it is a `.module/` folder beside `.profile/`. Both are optional. The engine reads nothing of a project but its `.profile/` and the modules that `.profile/` lists.

## The folders

```
spring-swap/                     the project
├── .profile/                    the project's profile
│   ├── profile.json
│   ├── load-order.json
│   ├── envs.json
│   └── .local/                  this machine's part of the load order and the envs, when needed
├── .module/                     the project's own module, when it has one
│   ├── module.json
│   └── content/
└── ...                          the project's own files
```

`.profile/` is an ordinary profile folder (`profiles.md`), and `.module/` an ordinary module (`modules.md`). `examples/project/` is a filled-in project.

`.profile/profile.json`:

```json
{ "name": "spring-swap-plan", "description": "The plan for the seed library's spring swap." }
```

The name is the project's profile's label, and the second word of its launchers when it is launched by itself (below). When it is missing, the name is the project folder's name.

`.profile/load-order.json` introduces the project's module by its path, relative to the file, and sets the options of the modules it changes:

```json
{
  "modules": [
    { "path": "../.module" },
    { "path": "../../process-folder/modules/seed-library", "options": { "label_style": "swap" } }
  ]
}
```

The project's module can be anywhere; `.module/` is only the recommended place. A path that differs per machine, and a secret option value, go into `.profile/.local/load-order.json`. `.profile/envs.json` holds the project's envs only (`load-order-and-settings.md`).

## How a launcher picks up a project's profile

1. The launcher looks for `.profile/profile.json` in the folder it starts in, and never in the folders above it.
2. When the engine knows that profile, the launcher lays it over the launched profile, wires the two together, and starts the agent on that wired folder.
3. When the engine does not know it, the launcher prints one line with the call that adds it, and starts the launched profile alone.
4. With no `.profile/` there, the launcher starts the launched profile alone.

A project's profile is used only once it is known, since a profile names modules whose scripts run in a session. A project cloned from elsewhere is therefore not used until the architect adds it:

```
python3 "<engine>/engine.py" register <project folder>
```

`register` adds every profile under the folder to the known profiles. Creating an atlas adds its profile too (see below), and so does `engine.py wire --profile <project folder>/.profile --brand <brand>`.

## Laid over a launched profile

While a project's profile is laid over a launched one:

- the launched profile is its base, and any `extends` in it is ignored.
- its load order, then its `.local/` load order, is laid over the launched profile's resolved load order, last, in the one form of every load order, and the `options` of its entries are laid over the settings of the whole chain (`load-order-and-settings.md`).
- its envs, then its `.local/` envs, are laid over the envs of the launched profile's whole chain.
- the session's variable `ENGINE_PROJECT_PROFILE_FOLDER` names its folder.

To see the result, give the project's profile to the `load-order` call or to the stack:

```
python3 "<engine>/engine.py" load-order --profile <profile folder> --project-profile <project folder>/.profile
```

## Where its wired folder is

Nothing is written into the project. The wired folder of a launched profile with a project's profile laid over it is in the launched profile's `.local/` folder, under the project's key:

```
<launched profile>/.local/projects/<project key>/wired/<brand>/
```

The project key is made from the path of the project's folder, the folder that holds `.profile/`. So two projects never share a wired folder, even when their profiles have one name, and each pair of a launched profile and a project has a wired folder of its own. An agent that keeps its login in its configuration folder asks for a login once in each wired folder.

## Launched by itself

A project's profile that lists a brand can also be launched by itself. `register` writes its launcher, `<brand>-<project's profile name>`, and launched that way it builds on the profile its `extends` names, or else on the engine's own profile, and its wired folder is its own `.profile/.local/wired/<brand>/`. A project's profile that lists no brand gets no launcher, and is only laid over.

## An atlas

An atlas is a project folder where the records of a project are tracked, with a map that says where each type of record is stored. An atlas is a project whose profile sets the option `project` of the stock module `project-atlas`, and whose option `records` of that module is the map:

```json
{
  "modules": [
    { "path": "../.module" },
    {
      "path": "engine:modules/project-atlas",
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
  ]
}
```

An atlas is created with the procedure `create-atlas` of `project-atlas` in a session, or with its script:

```
python3 "<engine>/engine.py" run engine:modules/project-atlas atlas create --folder <folder> --name <name> --project <project>
```

The architect gives the folder, the name, and the project: nothing is defaulted, and the folder above the atlas's folder must exist. Creating an atlas always writes its `.profile/` and adds it to the known profiles, and writes a `.module/` only with `--module`. `modules/project-atlas/README.md` gives the module's options, and `modules/project-atlas/docs/atlas-script.md` its script.
