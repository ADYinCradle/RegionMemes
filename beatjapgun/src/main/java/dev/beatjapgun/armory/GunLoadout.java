package dev.beatjapgun.armory;

import com.mojang.datafixers.util.Either;
import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.beatjapgun.industry.MaterialTier;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import net.minecraft.core.component.DataComponents;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.CustomModelData;

public record GunLoadout(int rounds, List<Fitting> fittings) {
    public record Fitting(int slot, WorkshopModule part, MaterialTier tier) {
        public Fitting(int slot, WorkshopModule part) { this(slot, part, MaterialTier.FACTORY); }

        private static final Codec<Fitting> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.intRange(0, WorkshopMenu.MAX_SLOTS - 1).fieldOf("slot").forGetter(Fitting::slot),
                WorkshopModule.CODEC.fieldOf("part").forGetter(Fitting::part),
                MaterialTier.CODEC.optionalFieldOf("tier", MaterialTier.FACTORY).forGetter(Fitting::tier)
        ).apply(i, Fitting::new));
    }
    public static final GunLoadout EMPTY = new GunLoadout(0, List.of());
    private static final WorkshopModule[] MODEL_MODULES = WorkshopModule.values();
    static final CustomModelData FACTORY_MODEL = new CustomModelData(List.of(), List.of(false, false),
            EMPTY.modelStrings(MaterialTier.FACTORY.getSerializedName()), List.of());
    private static final int MAX_ROUNDS = java.util.Arrays.stream(WeaponBody.values())
            .mapToInt(body -> body.capacity + body.slotCount * magazineBonus(body)).max().orElseThrow();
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
    public WorkshopModule installed(int slot) {
        for (var fitting : fittings) if (fitting.slot == slot) return fitting.part;
        return null;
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
    public double range(WeaponBody body) { return body.range * (1 + .25 * count(WorkshopModule.CALIBRATION_SCREW)); }
    public int reloadTicks(WeaponBody body) { return reloadTicks(body, 1); }
    int reloadTicks(WeaponBody body, double multiplier) {
        return Math.max(1, (int)Math.round(body.reloadTicks * Math.pow(.75, count(WorkshopModule.QUICK_RELEASE)) * multiplier));
    }
    public float damage(WeaponBody body, Entity target) {
        return target.typeHolder().is(Armory.JAPANESE_FACTION)
                ? body.damage * (1 + .25F * count(WorkshopModule.BUDDY_PORTRAIT)) : body.damage;
    }
    public void setRounds(ItemStack stack, int amount) {
        stack.set(Armory.LOADOUT.get(), new GunLoadout(amount, fittings));
    }
    public GunLoadout changeModule(ItemStack stack, WeaponBody body, int slot, WorkshopModule next) {
        if (slot < 0 || slot >= body.slotCount) throw new IllegalArgumentException("Inactive fitting slot " + slot);
        var changed = new ArrayList<>(fittings);
        changed.removeIf(f -> f.slot == slot);
        if (next != null) changed.add(new Fitting(slot, next));
        var state = new GunLoadout(rounds, changed);
        var result = new GunLoadout(Math.min(rounds, state.capacity(body)), changed);
        stack.set(Armory.LOADOUT.get(), result);
        result.updateModelData(stack);
        return result;
    }

    public void updateModelData(ItemStack stack) {
        var previous = stack.getOrDefault(DataComponents.CUSTOM_MODEL_DATA, CustomModelData.EMPTY);
        var tier = MaterialTier.of(stack);
        if (fittings.isEmpty() && tier == MaterialTier.FACTORY && previous == FACTORY_MODEL) return;
        String bodyTier = tier.getSerializedName();
        boolean scope = has(WorkshopModule.SCOPE), magazine = has(WorkshopModule.EXTENDED_MAGAZINE);
        var flags = previous.flags();
        if (flags.size() >= 2 && flags.get(0) == scope && flags.get(1) == magazine
                && matchesModelStrings(previous.strings(), bodyTier)) return;

        var updatedFlags = new ArrayList<>(flags);
        while (updatedFlags.size() < 2) updatedFlags.add(false);
        updatedFlags.set(0, scope);
        updatedFlags.set(1, magazine);
        stack.set(DataComponents.CUSTOM_MODEL_DATA, new CustomModelData(previous.floats(), List.copyOf(updatedFlags),
                modelStrings(bodyTier), previous.colors()));
    }

    private boolean matchesModelStrings(List<String> strings, String bodyTier) {
        if (strings.size() != MODEL_MODULES.length + 1 || !bodyTier.equals(strings.getFirst())) return false;
        for (var part : MODEL_MODULES) if (!modelTier(part).equals(strings.get(part.ordinal() + 1))) return false;
        return true;
    }

    private List<String> modelStrings(String bodyTier) {
        var strings = new ArrayList<String>(MODEL_MODULES.length + 1);
        strings.add(bodyTier);
        for (var part : MODEL_MODULES) strings.add(modelTier(part));
        return List.copyOf(strings);
    }

    private String modelTier(WorkshopModule part) {
        MaterialTier highest = null;
        for (var fitting : fittings) {
            if (fitting.part == part && (highest == null || fitting.tier.compareTo(highest) > 0)) highest = fitting.tier;
        }
        return highest == null ? "none" : highest.getSerializedName();
    }
}
