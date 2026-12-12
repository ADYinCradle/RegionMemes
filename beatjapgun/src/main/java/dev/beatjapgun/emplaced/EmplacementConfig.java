package dev.beatjapgun.emplaced;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.GunTierConfig;
import dev.beatjapgun.industry.MaterialTier;
import java.util.EnumMap;
import java.util.Locale;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.common.ModConfigSpec;

public final class EmplacementConfig {
    private static final ModConfigSpec SPEC;
    public static final ModConfigSpec.BooleanValue TERRAIN;
    public static final ModConfigSpec.IntValue DEPLOY, LARGE_DEPLOY, PACK;
    public static final ModConfigSpec.DoubleValue CRACK_RADIUS, ZOOM;
    public static final ModConfigSpec.DoubleValue SPREAD, RECOIL_PITCH, RECOIL_YAW;
    static final ModConfigSpec.BooleanValue SHAKE_ENABLED;
    static final ModConfigSpec.DoubleValue SHAKE_STRENGTH, SHAKE_RANGE;
    private static final ModConfigSpec CLIENT_SPEC;
    public static final ModConfigSpec.DoubleValue LOCAL_SHAKE;
    private static final EnumMap<MaterialTier, ModConfigSpec.DoubleValue> BONUSES = new EnumMap<>(MaterialTier.class);

    public enum Kind {
        MAXIM_TYPE24(1, "rifle_ammo"), TYPE92_HMG(1, "rifle_ammo"),
        MORTAR_82(1, "mortar_shell_82mm"), TYPE89_DISCHARGER(1, "type_89_discharger_round"),
        BARREL_PROJECTOR(2, "satchel_charge"),
        TYPE92_INFANTRY_GUN(3, "shell_standard"), TYPE41_MOUNTAIN_GUN(3, "shell_standard"),
        BOFORS_75MM_MOUNTAIN_GUN(3, "shell_standard"), TYPE94_37MM_AT_GUN(3, "shell_37mm"),
        PAK36(3, "shell_37mm"), TYPE96_150MM_HOWITZER(3, "shell_heavy"), SFH18(3, "shell_heavy");

        private final int size;
        private final String ammo;
        private ModConfigSpec.IntValue capacity, interval, reload, range;
        private ModConfigSpec.DoubleValue damage, radius, power, fortRadius;

        Kind(int size, String ammo) {
            this.size = size;
            this.ammo = ammo;
        }

        public String id() { return name().toLowerCase(Locale.ROOT); }
        public boolean machineGun() { return this == MAXIM_TYPE24 || this == TYPE92_HMG; }
        public boolean indirect() { return !machineGun() && this != TYPE94_37MM_AT_GUN && this != PAK36; }
        public int size() { return size; }
        public int deployTicks() { return (size == 3 ? LARGE_DEPLOY : DEPLOY).get(); }
        public int capacity() { return machineGun() ? capacity.get() : 1; }
        public int interval() { return interval.get(); }
        public int reload() { return reload.get(); }
        public int range() { return range.get(); }
        public Item ammo() { return BuiltInRegistries.ITEM.getValue(Armory.id(ammo)); }
        public double radius() { return machineGun() ? 0 : radius.get(); }
        double power() { return power.get(); }
        double fortRadius() { return fortRadius.get(); }

        float damage(ItemStack kit) {
            if (!machineGun()) return damage.get().floatValue();
            return (float) Math.min(GunTierConfig.BODY_DAMAGE_CAP.get(), damage.get() + BONUSES.get(MaterialTier.of(kit)).get());
        }

        private void define(ModConfigSpec.Builder builder, int rounds, int ticks, int distance, double base) {
            builder.push(id());
            if (machineGun()) capacity = builder.defineInRange("capacity", rounds, 1, 1000);
            interval = builder.defineInRange("interval_ticks", ticks, 1, 1200);
            reload = builder.defineInRange("reload_ticks", machineGun() ? 60 : ticks, 1, 1200);
            range = builder.defineInRange("range", distance, 1, 256);
            damage = builder.defineInRange("damage", base, 0.0, 1000.0);
            builder.pop();
        }

        private void shell(ModConfigSpec.Builder builder, int ticks, int distance, double base,
                double blast, double strength, double fort) {
            define(builder, 1, ticks, distance, base);
            builder.push(this == MORTAR_82 ? "blast" : id());
            radius = builder.defineInRange("damage_radius", blast, .5, 32.0);
            power = builder.defineInRange("block_power", strength, .5, 12.0);
            fortRadius = builder.defineInRange("fortification_radius", fort, 0.0, 12.0);
            builder.pop();
        }

        public static Kind of(BlockState state) {
            return valueOf(BuiltInRegistries.BLOCK.getKey(state.getBlock()).getPath().toUpperCase(Locale.ROOT));
        }
    }

    static {
        var builder = new ModConfigSpec.Builder();
        TERRAIN = builder.define("destroy_blocks", true);
        ZOOM = builder.defineInRange("zoom", 2.0, 1.0, 8.0);
        DEPLOY = builder.defineInRange("deploy_ticks", 30, 1, 1200);
        LARGE_DEPLOY = builder.defineInRange("large_deploy_ticks", 60, 1, 1200);
        PACK = builder.defineInRange("pack_ticks", 20, 1, 1200);
        Kind.MAXIM_TYPE24.define(builder, 250, 2, 65, 13);
        Kind.TYPE92_HMG.define(builder, 30, 3, 65, 14);
        Kind.MORTAR_82.shell(builder, 80, 110, 112, 8, 4, 3);
        Kind.TYPE89_DISCHARGER.shell(builder, 40, 55, 96, 5, 3, 2);
        Kind.BARREL_PROJECTOR.shell(builder, 120, 40, 160, 12, 6, 3);
        Kind.TYPE92_INFANTRY_GUN.shell(builder, 60, 96, 128, 7, 4, 3);
        Kind.TYPE41_MOUNTAIN_GUN.shell(builder, 80, 120, 144, 10, 5, 4);
        Kind.BOFORS_75MM_MOUNTAIN_GUN.shell(builder, 90, 128, 144, 10, 5, 4);
        Kind.TYPE94_37MM_AT_GUN.shell(builder, 40, 96, 152, 4, 3, 2);
        Kind.PAK36.shell(builder, 50, 104, 156, 4, 3, 2);
        Kind.TYPE96_150MM_HOWITZER.shell(builder, 160, 144, 192, 16, 7, 5);
        Kind.SFH18.shell(builder, 180, 160, 192, 16, 7, 5);
        builder.push("machine_gun");
        SPREAD = builder.defineInRange("spread_degrees", 1.25, 0.0, 45.0);
        RECOIL_PITCH = builder.defineInRange("recoil_pitch_degrees", .75, 0.0, 45.0);
        RECOIL_YAW = builder.defineInRange("recoil_yaw_degrees", .24, 0.0, 45.0);
        builder.pop();
        builder.push("blast");
        CRACK_RADIUS = builder.defineInRange("crack_radius", 1.5, 0.0, 12.0);
        builder.pop();
        builder.comment("Camera shake at both ends of a cannon shot. Strength and range multiply each caliber's defaults.").push("shake");
        SHAKE_ENABLED = builder.define("enabled", true);
        SHAKE_STRENGTH = builder.defineInRange("strength", 1.0, 0.0, 2.0);
        SHAKE_RANGE = builder.defineInRange("range", 1.0, 0.0, 4.0);
        builder.pop();
        builder.push("mounted_damage_bonus");
        for (var tier : MaterialTier.values()) {
            double bonus = switch (tier) {
                case FACTORY -> 0;
                case GOLD -> 2;
                case DIAMOND -> 4;
                case COMPRESSED_GOLD -> 6;
                case NETHERITE -> 8;
                case STAR -> 12;
            };
            BONUSES.put(tier, builder.defineInRange(tier.getSerializedName(), bonus, 0.0, 1000.0));
        }
        builder.pop();
        SPEC = builder.build();

        var client = new ModConfigSpec.Builder();
        LOCAL_SHAKE = client.comment("Local cannon shake multiplier. Set to 0 to disable.")
                .defineInRange("shake_scale", 1.0, 0.0, 1.0);
        CLIENT_SPEC = client.build();
    }

    public static void register(ModContainer container) {
        container.registerConfig(ModConfig.Type.SYNCED, SPEC, "beatjapgun-emplaced-server.toml");
        container.registerConfig(ModConfig.Type.CLIENT, CLIENT_SPEC, "beatjapgun-emplaced-client.toml");
    }
}
