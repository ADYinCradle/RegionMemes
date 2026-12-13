package dev.beatjapworld;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.Optional;
import net.minecraft.core.Vec3i;
import net.minecraft.world.level.chunk.ChunkGeneratorStructureState;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadStructurePlacement;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadType;

// Keep random spread so the vanilla structure locator can enumerate the same candidates.
final class DualExclusionPlacement extends RandomSpreadStructurePlacement {
    public static final MapCodec<RandomSpreadStructurePlacement> CODEC =
            RecordCodecBuilder.<RandomSpreadStructurePlacement>mapCodec(instance -> placementCodec(instance).and(instance.group(
                    Codec.intRange(0, 4096).fieldOf("spacing").forGetter(RandomSpreadStructurePlacement::spacing),
                    Codec.intRange(0, 4096).fieldOf("separation").forGetter(RandomSpreadStructurePlacement::separation),
                    RandomSpreadType.CODEC.optionalFieldOf("spread_type", RandomSpreadType.LINEAR)
                            .forGetter(RandomSpreadStructurePlacement::spreadType),
                    ExclusionZone.CODEC.fieldOf("additional_exclusion_zone").forGetter(p -> ((DualExclusionPlacement) p).additional)
            )).apply(instance, DualExclusionPlacement::new)).validate(p -> p.spacing() > p.separation()
                    ? DataResult.success(p) : DataResult.error(() -> "Spacing has to be larger than separation"));

    private final ExclusionZone additional;

    private DualExclusionPlacement(Vec3i offset, FrequencyReductionMethod method, float frequency, int salt,
                                   Optional<ExclusionZone> exclusion, int spacing, int separation,
                                   RandomSpreadType spreadType, ExclusionZone additional) {
        super(offset, method, frequency, salt, exclusion, spacing, separation, spreadType);
        this.additional = additional;
    }

    @Override
    public boolean applyInteractionsWithOtherStructures(ChunkGeneratorStructureState state, int x, int z) {
        return super.applyInteractionsWithOtherStructures(state, x, z)
                && !state.hasStructureChunkInRange(additional.otherSet(), x, z, additional.chunkCount());
    }

    @Override
    public MapCodec<RandomSpreadStructurePlacement> codec() {
        return CODEC;
    }
}
