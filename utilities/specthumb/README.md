# specthumb

Optional Linux Freedesktop thumbnailer written in pure Spec. Reads the `.specbuild/app-icon.svg` embedded inside any `SPECBNDL` executable (stamped with `SPEC` in ELF `e_ident[9..12]`), rasterizes it with `SvgRenderer`, and outputs a PNG thumbnail for file managers (Nautilus, Dolphin, Thunar, Nemo).

## Usage

```bash
# Install user-level MIME type + Freedesktop thumbnailer
bin/specthumb --install

# Uninstall
bin/specthumb --uninstall

# Generate a PNG thumbnail directly
bin/specthumb /path/to/app /tmp/out.png 128
```
