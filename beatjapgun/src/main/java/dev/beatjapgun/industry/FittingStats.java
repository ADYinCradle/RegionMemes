package dev.beatjapgun.industry;

import java.util.Map;

public record FittingStats(Portrait portrait, Calibration calibration, double quickReleaseReloadTime, double magazineReloadTime,
                           Scope scope, Bayonet bayonet, Bipod bipod, double slingSwapTime) {
    public record Portrait(double damageBonus, double aimTime) {}
    public record Calibration(double rangeBonus, double aimTime) {}
    public record Scope(double aimTime, float sway) {}
    public record Bayonet(float damage, double attackSpeed, int bonusKnockback) {}
    public record Bipod(double recoil, double setupTime) {}

    private static final Map<MaterialTier, FittingStats> BY_TIER = Map.of(
            MaterialTier.FACTORY, new FittingStats(new Portrait(.25, 1), new Calibration(.25, 1), .75, 1,
                    new Scope(1, 1), new Bayonet(7, 1, 0), new Bipod(.30, 1), .50),
            MaterialTier.GOLD, new FittingStats(new Portrait(.25, .95), new Calibration(.25, .90), .70, .88,
                    new Scope(.82, 1), new Bayonet(7, 1.10, 0), new Bipod(.30, .80), .42),
            MaterialTier.DIAMOND, new FittingStats(new Portrait(.27, 1), new Calibration(.30, 1), .72, .95,
                    new Scope(.90, .90F), new Bayonet(8, 1, 0), new Bipod(.27, 1), .46),
            MaterialTier.NETHERITE, new FittingStats(new Portrait(.29, 1), new Calibration(.35, 1), .69, .90,
                    new Scope(.85, .85F), new Bayonet(9, 1, 0), new Bipod(.24, 1), .42),
            MaterialTier.STAR, new FittingStats(new Portrait(.31, 1), new Calibration(.40, 1), .66, .85,
                    new Scope(.80, .80F), new Bayonet(9.5F, 1, 1), new Bipod(.22, 1), .38));

    public static FittingStats of(MaterialTier tier) { return BY_TIER.get(tier == MaterialTier.COMPRESSED_GOLD ? MaterialTier.GOLD : tier); }
}
