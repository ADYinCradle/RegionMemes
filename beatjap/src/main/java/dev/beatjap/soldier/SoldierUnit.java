package dev.beatjap.soldier;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.beatjap.Beatjap;
import java.util.random.RandomGenerator;
import net.minecraft.core.Registry;
import net.minecraft.core.RegistryAccess;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.util.ExtraCodecs;
import net.minecraft.util.RandomSource;
import net.neoforged.neoforge.registries.NewDatapackRegistryEvent;
import org.jspecify.annotations.Nullable;

public record SoldierUnit(SoldierFaction faction, Identifier texture, int weight) {
    public static final ResourceKey<Registry<SoldierUnit>> REGISTRY =
            ResourceKey.createRegistryKey(Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "soldier_unit"));
    private static final Codec<SoldierUnit> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            SoldierFaction.CODEC.fieldOf("faction").forGetter(SoldierUnit::faction),
            Identifier.CODEC.fieldOf("texture").forGetter(SoldierUnit::texture),
            ExtraCodecs.NON_NEGATIVE_INT.fieldOf("weight").forGetter(SoldierUnit::weight)
    ).apply(instance, SoldierUnit::new));

    public static void register(NewDatapackRegistryEvent event) {
        event.worldRegistry(REGISTRY, CODEC, CODEC);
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
