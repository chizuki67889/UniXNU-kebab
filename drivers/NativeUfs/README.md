# NativeUfs

Reference copy of the native UFS driver from the SM8550 port. It is **not built
here**: `configs/kebab_defconfig` keeps `CONFIG_XNU_NATIVE_UFS=n`, because this
port drives storage through the BSD `kebab_ufs.c` driver that ends up in
`bsd/dev/` of the build tree.

Kept for comparison while the kebab data path is unfinished; see
[`docs/bring-up.md`](../../docs/bring-up.md) for the measurements and
[`porting.toml`](../../porting.toml) for the storage record.
