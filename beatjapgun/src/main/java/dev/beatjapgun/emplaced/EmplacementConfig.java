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
    public static final ModConfigSpec.DoubleValue RADIUS, POWER, FORT_RADIUS, CRACK_RADIUS, ZOOM;
    public static final ModConfigSpec.DoubleValue SPREAD, RECOIL_PITCH, RECOIL_YAW;
    private static final EnumMap<MaterialTier, ModConfigSpec.DoubleValue> BONUSES = new EnumMap<>(MaterialTier.class);

    public enum Kind {
        MAXIM_TYPE24, TYPE92_HMG, MORTAR_82;

        private ModConfigSpec.IntValue capacity, interval, reload, range;
        private ModConfigSpec.DoubleValue damage;

        public String id() { return name().toLowerCase(Locale.ROOT); }
        public boolean machineGun() { return this == MAXIM_TYPE24 || this == TYPE92_HMG; }
        public boolean indirect() { return this == MORTAR_82; }
        public int capacity() { return indirect() ? 1 : capacity.get(); }
        public int interval() { return interval.get(); }
        public int reload() { return reload.get(); }
        public int range() { return range.get(); }
        public Item ammo() {
            return indirect() ? BuiltInRegistries.ITEM.getValue(Armory.id("mortar_shell_82mm")) : Armory.RIFLE_AMMO.get();
        }

        float damage(ItemStack kit) {
            if (indirect()) return damage.get().floatValue();
            return (float) Math.min(GunTierConfig.BODY_DAMAGE_CAP.get(), damage.get() + BONUSES.get(MaterialTier.of(kit)).get());
        }

        private void define(ModConfigSpec.Builder builder, int rounds, int ticks, int distance, double base) {
            builder.push(id());
            if (!indirect()) capacity = builder.defineInRange("capacity", rounds, 1, 1000);
            interval = builder.defineInRange("interval_ticks", ticks, 1, 1200);
            reload = builder.defineInRange("reload_ticks", indirect() ? ticks : 60, 1, 1200);
            range = builder.defineInRange("range", distance, 1, 256);
            damage = builder.defineInRange("damage", base, 0.0, 1000.0);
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
        Kind.MAXIM_TYPE24.define(builder, 250, 2, 65, 13);
        Kind.TYPE92_HMG.define(builder, 30, 3, 65, 14);
        Kind.MORTAR_82.define(builder, 1, 80, 110, 112);
        builder.push("machine_gun");
        SPREAD = builder.defineInRange("spread_degrees", 1.25, 0.0, 45.0);
        RECOIL_PITCH = builder.defineInRange("recoil_pitch_degrees", .75, 0.0, 45.0);
        RECOIL_YAW = builder.defineInRange("recoil_yaw_degrees", .24, 0.0, 45.0);
        builder.pop();
        builder.push("blast");
        RADIUS = builder.defineInRange("damage_radius", 8.0, .5, 32.0);
        POWER = builder.defineInRange("block_power", 4.0, .5, 12.0);
        FORT_RADIUS = builder.defineInRange("fortification_radius", 3.0, 0.0, 12.0);
        CRACK_RADIUS = builder.defineInRange("crack_radius", 1.5, 0.0, 12.0);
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
    }

    public static void register(ModContainer container) {
        container.registerConfig(ModConfig.Type.SYNCED, SPEC, "beatjapgun-emplaced-server.toml");
    }
}
