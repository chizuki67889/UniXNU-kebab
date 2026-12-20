/*
 * Kebab bring-up stubs.
 *
 * The UniXNU XNU patches reference device probe entry points that only exist
 * when the matching native driver archive is linked.  The kebab kernel does not
 * build those drivers yet, so this archive provides weak no-op definitions.
 * Weak symbols let a real driver override them later.
 */
#define KSTUB __attribute__((weak))

KSTUB void native_adreno_firmware_probe(void) {}
KSTUB void native_constants_probe(void) {}
KSTUB void native_legacy_display_late_probe(void) {}
KSTUB void native_legacy_display_probe(void) {}
KSTUB void native_mobile_display_provider_probe(void) {}
KSTUB void native_mobile_graphics_client_probe(void) {}
KSTUB void native_offline_gpu_publish(void) {}
KSTUB void native_verified_root_probe(void) {}

KSTUB void native_owner_root_accepted_checkpoint(int a, int b) { (void)a; (void)b; }
KSTUB void native_owner_root_checkpoint(int a, int b, int c) { (void)a; (void)b; (void)c; }
KSTUB int  native_owner_publish_boot_manifest(int a, const char *b, int c, const char *d)
{ (void)a; (void)b; (void)c; (void)d; return 0; }
KSTUB int  native_verified_block_root_authorized(int a) { (void)a; return 0; }
KSTUB int  native_verified_block_volume_device(const char *a, int *b, char *c, unsigned long d)
{ (void)a; (void)b; (void)c; (void)d; return 0; }
KSTUB int  native_ram_block_volume_seed(const char *a, int *b, char *c, unsigned long d,
                                        unsigned long *e, unsigned long *f, unsigned char *g)
{ (void)a; (void)b; (void)c; (void)d; (void)e; (void)f; (void)g; return 0; }

/*
 * Newer ArmCpu revisions install a platform sleep hook through this data
 * symbol (declared weak_import there).  The kebab kernel has no platform sleep
 * path yet, so define it as a null pointer the component can fill in.
 */
KSTUB void (*arm64_platform_sleep_hook)(int boot_cpu);

/*
 * Newer ArmCpu revisions also reference the platform idle hooks and the
 * optional legacy display / GPU state as weak imports.  Provide weak zero
 * defaults so a clean kernel link resolves them; real drivers override them
 * when linked.
 */
KSTUB void (*arm64_platform_idle_enter_hook)(int cpu_id, int no_local_timer, void *migrate_local_timers);
KSTUB void (*arm64_platform_idle_resume_hook)(int cpu_id);
KSTUB volatile unsigned int native_legacy_panel_off = 0;
KSTUB int sheng_sched_has_active_gpu_render(void) { return 0; }
