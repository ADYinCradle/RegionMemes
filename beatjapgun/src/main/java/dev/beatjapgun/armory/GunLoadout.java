package dev.beatjapgun.armory;

import com.mojang.datafixers.util.Either;
import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.beatjapgun.compat.SkillLink;
import dev.beatjapgun.enchant.GunEnchantConfig;
import dev.beatjapgun.industry.FittingStats;
import dev.beatjapgun.industry.GunTierEffects;
import dev.beatjapgun.industry.MaterialTier;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import net.minecraft.core.component.DataComponents;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.CustomModelData;
import org.jspecify.annotations.Nullable;

public record GunLoadout(int rounds, List<Fitting> fittings) {
    public record Fitting(int slot, WorkshopModule part, MaterialTier tier) {
        private static final Codec<Fitting> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.intRange(0, WorkshopMenu.MAX_SLOTS - 1).fieldOf("slot").forGetter(Fitting::slot),
                WorkshopModule.CODEC.fieldOf("part").forGetter(Fitting::part),
                MaterialTier.CODEC.optionalFieldOf("tier", MaterialTier.FACTORY).forGetter(Fitting::tier)
        ).apply(i, Fitting::new));

        public Fitting(int slot, WorkshopModule part) { this(slot, part, MaterialTier.FACTORY); }
    }
    private static final WorkshopModule[] MODEL_PARTS = WorkshopModule.values();
    public static final GunLoadout EMPTY = new GunLoadout(0, List.of());
    static final CustomModelData FACTORY_MODEL = EMPTY.modelData(MaterialTier.FACTORY, CustomModelData.EMPTY, false, false);
    // Keep saves readable after a config change, including two levels at +100% each.
    private static final int MAX_ROUNDS = java.util.Arrays.stream(WeaponBody.values())
            .mapToInt(body -> 3 * body.capacity + body.slotCount * magazineBonus(body)).max().orElseThrow();
    private static final Codec<GunLoadout> CURRENT = RecordCodecBuilder.<GunLoadout>create(i -> i.group(
            Codec.intRange(0, MAX_ROUNDS).fieldOf("rounds").forGetter(GunLoadout::rounds),
            Fitting.CODEC.listOf(0, WorkshopMenu.MAX_SLOTS).fieldOf("slots").forGetter(GunLoadout::fittings)
    ).apply(i, GunLoadout::new)).validate(state ->
            state.fittings.stream().map(Fitting::slot).distinct().count() == state.fittings.size()
                    ? DataResult.success(state) : DataResult.error(() -> "Duplicate fitting slot"));
    private record Legacy(int rounds, List<String> modules) {
        static final Codec<Legacy> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.intRange(0, 64).fieldOf("rounds").forGetter(Legacy::rounds),
                Codec.STRING.listOf(0, 5).fieldOf("modules").forGetter(Legacy::modules)
        ).apply(i, Legacy::new));
        GunLoadout migrate() {
            var kept = new ArrayList<Fitting>();
            for (String id : modules) {
                if (id.equals("scope") || id.equals("extended_magazine")) {
                    kept.add(new Fitting(kept.size(), id.equals("scope") ? WorkshopModule.SCOPE : WorkshopModule.EXTENDED_MAGAZINE));
                }
            }
            return new GunLoadout(rounds, kept);
        }
    }
    public static final Codec<GunLoadout> CODEC = Codec.either(CURRENT, Legacy.CODEC)
            .xmap(e -> e.map(s -> s, Legacy::migrate), Either::left);

    public GunLoadout { fittings = fittings.stream().sorted(Comparator.comparingInt(Fitting::slot)).toList(); }
    public static GunLoadout of(ItemStack stack) { return stack.getOrDefault(Armory.LOADOUT.get(), EMPTY); }
    public @Nullable Fitting fittingAt(int slot) {
        for (var fitting : fittings) if (fitting.slot == slot) return fitting;
        return null;
    }
    public @Nullable WorkshopModule installed(int slot) {
        var fitting = fittingAt(slot);
        return fitting == null ? null : fitting.part;
    }
    public @Nullable MaterialTier highestTier(WorkshopModule part) {
        MaterialTier highest = null;
        for (var fitting : fittings) {
            if (fitting.part == part && (highest == null || fitting.tier.compareTo(highest) > 0)) highest = fitting.tier;
        }
        return highest;
    }
    public int count(WorkshopModule part) {
        int count = 0;
        for (var fitting : fittings) if (fitting.part == part) count++;
        return count;
    }
    public boolean has(WorkshopModule part) { return count(part) > 0; }
    private static int magazineBonus(WeaponBody body) { return (body.capacity + 1) / 2; }
    public int capacity(WeaponBody body) {
        return body.capacity + count(WorkshopModule.EXTENDED_MAGAZINE) * magazineBonus(body);
    }
    public int capacity(WeaponBody body, ItemStack gun) {
        return capacity(body) + GunEnchantConfig.extraRounds(gun, body.capacity);
    }
    public double range(WeaponBody body, ItemStack gun) {
        return range(body, MaterialTier.of(gun)) * GunEnchantConfig.rangeMultiplier(gun);
    }
    public double range(WeaponBody body) { return range(body, MaterialTier.FACTORY); }
    public double range(WeaponBody body, MaterialTier bodyTier) {
        double bonus = 0;
        for (var fitting : fittings) {
            if (fitting.part == WorkshopModule.CALIBRATION_SCREW)
                bonus += FittingStats.of(fitting.tier).calibration().rangeBonus();
        }
        return body.range * (1 + bonus) * GunTierEffects.rangeMultiplier(bodyTier);
    }
    public int reloadTicks(WeaponBody body) { return reloadTicks(body, MaterialTier.FACTORY); }
    public int reloadTicks(WeaponBody body, ItemStack gun, @Nullable Player player) {
        return reloadTicks(body.reloadTicks, gun, Armory.ammoFor(gun), player);
    }
    public int reloadTicks(int baseTicks, ItemStack gun, Item ammo, @Nullable Player player) {
        double gear = GunEnchantConfig.reloadMultiplier(gun);
        var tier = MaterialTier.of(gun);
        if (player == null) return reloadTicks(baseTicks, tier, gear, 1);
        return reloadTicks(baseTicks, tier, Armory.carriedReloadMultiplier(player, ammo) * gear, SkillLink.reloadTimeMultiplier(player));
    }
    public int reloadTicks(WeaponBody body, MaterialTier bodyTier) {
        return reloadTicks(body, bodyTier, 1);
    }
    public int reloadTicks(WeaponBody body, MaterialTier bodyTier, double extraMultiplier) {
        return reloadTicks(body.reloadTicks, bodyTier, extraMultiplier, 1);
    }
    private int reloadTicks(int baseTicks, MaterialTier bodyTier, double extraMultiplier, double personal) {
        double multiplier = extraMultiplier * GunTierEffects.handlingMultiplier(bodyTier);
        for (var fitting : fittings) {
            switch (fitting.part) {
                case QUICK_RELEASE -> multiplier *= FittingStats.of(fitting.tier).quickReleaseReloadTime();
                case EXTENDED_MAGAZINE -> multiplier *= FittingStats.of(fitting.tier).magazineReloadTime();
                default -> {}
            }
        }
        double equipmentTime = baseTicks * Math.max(.40, multiplier);
        return (int)Math.ceil(equipmentTime * personal);
    }
    public double aimTimeMultiplier(MaterialTier bodyTier) {
        var scope = highestTier(WorkshopModule.SCOPE);
        double multiplier = scope == null ? 1 : FittingStats.of(scope).scope().aimTime();
        for (var fitting : fittings) {
            if (fitting.part == WorkshopModule.CALIBRATION_SCREW)
                multiplier *= FittingStats.of(fitting.tier).calibration().aimTime();
            if (fitting.part == WorkshopModule.BUDDY_PORTRAIT)
                multiplier *= FittingStats.of(fitting.tier).portrait().aimTime();
        }
        return Math.max(.60, multiplier * GunTierEffects.handlingMultiplier(bodyTier));
    }
    public float scopeSwayMultiplier() {
        var scope = highestTier(WorkshopModule.SCOPE);
        return scope == null ? 1 : FittingStats.of(scope).scope().sway();
    }
    public float damage(WeaponBody body, Player shooter, ItemStack gun, Entity target, double distance) {
        double bonus = HistoricGun.isAiming(shooter) && shooter.getUseItem() == gun ? GunEnchantConfig.steadyDamage(gun) : 0;
        if (distance > GunEnchantConfig.longShotDistance()) bonus = Math.max(bonus, GunEnchantConfig.longShotDamage(gun));
        double damage = GunTierEffects.bodyDamage(body, MaterialTier.of(gun), bonus);
        if (target.typeHolder().is(Armory.JAPANESE_FACTION)) {
            double portrait = 0;
            for (var fitting : fittings) {
                if (fitting.part == WorkshopModule.BUDDY_PORTRAIT)
                    portrait += FittingStats.of(fitting.tier).portrait().damageBonus();
            }
            damage *= 1 + portrait;
        }
        return (float) damage;
    }

    public void setRounds(ItemStack stack, int amount) {
        stack.set(Armory.LOADOUT.get(), new GunLoadout(amount, fittings));
    }
    public GunLoadout changeModule(ItemStack stack, WeaponBody body, int slot, @Nullable WorkshopModule next) {
        return changeModule(stack, body, slot, next, MaterialTier.FACTORY);
    }
    public GunLoadout changeModule(ItemStack stack, WeaponBody body, int slot, @Nullable WorkshopModule next, MaterialTier tier) {
        if (slot < 0 || slot >= body.slotCount) throw new IllegalArgumentException("Inactive fitting slot " + slot);
        var changed = new ArrayList<>(fittings);
        changed.removeIf(f -> f.slot == slot);
        if (next != null) changed.add(new Fitting(slot, next, tier));
        var state = new GunLoadout(rounds, changed);
        var result = new GunLoadout(Math.min(rounds, state.capacity(body, stack)), changed);
        stack.set(Armory.LOADOUT.get(), result);
        syncModelData(stack);
        return result;
    }

    public static void syncModelData(ItemStack stack) {
        var tier = MaterialTier.of(stack);
        var model = stack.getOrDefault(DataComponents.CUSTOM_MODEL_DATA, CustomModelData.EMPTY);
        var strings = model.strings();
        String tierName = tier.getSerializedName();
        boolean tierMatches = !strings.isEmpty() && strings.getFirst().equals(tierName);
        CustomModelData updated;
        if (stack.getItem() instanceof HistoricGun) {
            var loadout = of(stack);
            var flags = model.flags();
            boolean scoped = loadout.has(WorkshopModule.SCOPE), extended = loadout.has(WorkshopModule.EXTENDED_MAGAZINE);
            boolean matches = tierMatches && strings.size() >= 1 + MODEL_PARTS.length
                    && flags.size() >= 2 && flags.get(0) == scoped && flags.get(1) == extended;
            for (int i = 0; matches && i < MODEL_PARTS.length; i++)
                matches = strings.get(i + 1).equals(loadout.modelTier(MODEL_PARTS[i]));
            if (matches) return;
            updated = loadout.modelData(tier, model, scoped, extended);
        } else {
            if (tierMatches) return;
            var updatedStrings = new ArrayList<>(strings);
            if (updatedStrings.isEmpty()) updatedStrings.add(tierName);
            else updatedStrings.set(0, tierName);
            updated = new CustomModelData(model.floats(), model.flags(), List.copyOf(updatedStrings), model.colors());
        }
        stack.set(DataComponents.CUSTOM_MODEL_DATA, updated);
    }

    private String modelTier(WorkshopModule part) {
        var tier = highestTier(part);
        return tier == null ? "none" : tier.getSerializedName();
    }

    private CustomModelData modelData(MaterialTier tier, CustomModelData previous, boolean scoped, boolean extended) {
        var strings = new ArrayList<String>(1 + MODEL_PARTS.length);
        strings.add(tier.getSerializedName());
        for (var part : MODEL_PARTS) strings.add(modelTier(part));
        if (previous.strings().size() > strings.size())
            strings.addAll(previous.strings().subList(strings.size(), previous.strings().size()));
        var flags = new ArrayList<>(List.of(scoped, extended));
        if (previous.flags().size() > flags.size())
            flags.addAll(previous.flags().subList(flags.size(), previous.flags().size()));
        return new CustomModelData(previous.floats(), List.copyOf(flags), List.copyOf(strings), previous.colors());
    }
}
