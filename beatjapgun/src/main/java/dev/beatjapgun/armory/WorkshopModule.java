package dev.beatjapgun.armory;

import com.mojang.serialization.Codec;
import dev.beatjapgun.industry.FittingStats;
import dev.beatjapgun.industry.MaterialTier;
import java.util.List;
import java.util.Locale;
import net.minecraft.network.chat.Component;
import net.minecraft.util.StringRepresentable;

public enum WorkshopModule implements StringRepresentable {
    BUDDY_PORTRAIT, EXTENDED_MAGAZINE, SCOPE, CALIBRATION_SCREW, QUICK_RELEASE, BAYONET, BIPOD, SLING;

    public static final Codec<WorkshopModule> CODEC = StringRepresentable.fromEnum(WorkshopModule::values);
    @Override
    public String getSerializedName() { return name().toLowerCase(Locale.ROOT); }
    public Component title() { return Component.translatable("item.beatjapgun." + getSerializedName()); }

    void describe(MaterialTier tier, List<Component> lines) {
        var stats = FittingStats.of(tier);
        String key = "module.beatjapgun." + getSerializedName();
        switch (this) {
            case BUDDY_PORTRAIT -> {
                lines.add(Component.translatable(key, Math.round(100 * stats.portrait().damageBonus())));
                reduction(lines, "aim_time", stats.portrait().aimTime());
            }
            case EXTENDED_MAGAZINE -> {
                lines.add(Component.translatable(key));
                reduction(lines, "reload_time", stats.magazineReloadTime());
            }
            case SCOPE -> {
                lines.add(Component.translatable(key));
                reduction(lines, "aim_time", stats.scope().aimTime());
                reduction(lines, "sway", stats.scope().sway());
            }
            case CALIBRATION_SCREW -> {
                lines.add(Component.translatable(key, Math.round(100 * stats.calibration().rangeBonus())));
                reduction(lines, "aim_time", stats.calibration().aimTime());
            }
            case QUICK_RELEASE -> {
                lines.add(Component.translatable(key));
                reduction(lines, "reload_time", stats.quickReleaseReloadTime());
            }
            case BAYONET -> {
                var blade = stats.bayonet();
                lines.add(Component.translatable(key, Component.keybind(Armory.MELEE_KEY), Armory.displayNumber(blade.damage())));
                if (blade.speedMultiplier() > 1) lines.add(Component.translatable(key + ".speed", Math.round(100 * (blade.speedMultiplier() - 1))));
                if (blade.bonusKnockback() > 0) lines.add(Component.translatable(key + ".knockback", blade.bonusKnockback()));
                if (blade.star()) lines.add(Component.translatable(key + ".shield"));
            }
            case BIPOD -> {
                lines.add(Component.translatable(key, Math.round(100 * (1 - stats.bipod().recoil()))));
                reduction(lines, "setup_time", stats.bipod().setupTime());
            }
            case SLING -> lines.add(Component.translatable(key, Math.round(100 * (1 - stats.slingSwapTime()))));
        }
    }

    private static void reduction(List<Component> lines, String stat, double multiplier) {
        if (multiplier < 1) lines.add(Component.translatable("module.beatjapgun." + stat, Math.round(100 * (1 - multiplier))));
    }
}
