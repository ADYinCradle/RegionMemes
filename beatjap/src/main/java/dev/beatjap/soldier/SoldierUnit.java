package dev.beatjap.soldier;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.beatjap.Beatjap;
import java.util.List;
import java.util.Optional;
import java.util.random.RandomGenerator;
import net.minecraft.core.Holder;
import net.minecraft.core.Registry;
import net.minecraft.core.RegistryAccess;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.util.ExtraCodecs;
import net.minecraft.util.RandomSource;
import net.neoforged.neoforge.registries.NewDatapackRegistryEvent;
import org.jspecify.annotations.Nullable;

public record SoldierUnit(SoldierFaction faction, SoldierTier tier, Identifier texture, int weight, List<Identifier> aliases,
        boolean slim, List<Identifier> parts) {
    public static final ResourceKey<Registry<SoldierUnit>> REGISTRY =
            ResourceKey.createRegistryKey(Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "soldier_unit"));
    private static final Codec<SoldierUnit> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            SoldierFaction.CODEC.fieldOf("faction").forGetter(SoldierUnit::faction),
            SoldierTier.CODEC.fieldOf("tier").forGetter(SoldierUnit::tier),
            Identifier.CODEC.fieldOf("texture").forGetter(SoldierUnit::texture),
            ExtraCodecs.NON_NEGATIVE_INT.fieldOf("weight").forGetter(SoldierUnit::weight),
            Identifier.CODEC.listOf().optionalFieldOf("aliases", List.of()).forGetter(SoldierUnit::aliases),
            Codec.BOOL.optionalFieldOf("slim", false).forGetter(SoldierUnit::slim),
            Identifier.CODEC.listOf().optionalFieldOf("parts", List.of()).forGetter(SoldierUnit::parts)
    ).apply(instance, SoldierUnit::new));

    public static void register(NewDatapackRegistryEvent event) {
        event.worldRegistry(REGISTRY, CODEC, CODEC);
    }

    /** Returns the standard unit holder for a faction and tier, if that entry is present and matches both. */
    public static Optional<Holder.Reference<SoldierUnit>> find(RegistryAccess registries, SoldierFaction faction, SoldierTier tier) {
        Identifier id = Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, faction.getSerializedName() + "_" + tier.getSerializedName());
        return registries.lookup(REGISTRY).flatMap(registry -> registry.get(id))
                .filter(holder -> holder.value().faction == faction && holder.value().tier == tier);
    }

    static @Nullable Identifier resolveAlias(RegistryAccess registries, SoldierFaction faction, Identifier id) {
        var registry = registries.lookup(REGISTRY).orElse(null);
        if (registry != null) {
            for (var entry : registry.entrySet()) {
                SoldierUnit unit = entry.getValue();
                if (unit.faction == faction && unit.aliases.contains(id)) {
                    return entry.getKey().identifier();
                }
            }
        }
        return null;
    }

    static @Nullable Identifier randomId(RegistryAccess registries, SoldierFaction faction, RandomSource random) {
        return randomId(registries, faction, random, null);
    }

    static @Nullable Identifier randomId(RegistryAccess registries, SoldierFaction faction, RandomSource random,
            @Nullable Identifier excluded) {
        var registry = registries.lookup(REGISTRY).orElse(null);
        if (registry == null) {
            return null;
        }

        RandomGenerator rolls = random::nextLong;
        long totalWeight = 0;
        Identifier selected = null;
        for (var entry : registry.entrySet()) {
            SoldierUnit unit = entry.getValue();
            Identifier id = entry.getKey().identifier();
            if (unit.faction == faction && unit.weight > 0 && !id.equals(excluded)) {
                // Replace the current choice with probability weight / totalWeight.
                totalWeight += unit.weight;
                if (rolls.nextLong(totalWeight) < unit.weight) {
                    selected = id;
                }
            }
        }
        return selected;
    }
}
