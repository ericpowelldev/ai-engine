# Plugins of Claude

After the settings file, the wiring installs each plugin that `enabledPlugins` sets to true and that the wired folder lacks. A dry run installs nothing.

- A marketplace that `extraKnownMarketplaces` declares is added once, before its first plugin.
- All installs share the time of `addons.plugin_install_seconds`. Those left when it is spent are named in one wiring issue.
- A failed install is a wiring issue, and the next plugin goes on. Failed and left plugins are recorded in `plugin-failures.json` in the module's folder of the wired folder and are not tried again the same day.
