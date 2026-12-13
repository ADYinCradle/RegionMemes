package dev.beatjapworld.end;

import com.mojang.serialization.MapCodec;
import java.util.Optional;
import java.util.function.Predicate;
import java.util.function.ToIntFunction;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.biome.Biomes;
import net.minecraft.world.level.biome.TheEndBiomeSource;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.levelgen.NoiseBasedChunkGenerator;
import net.minecraft.world.level.levelgen.NoiseGeneratorSettings;
import net.minecraft.world.level.levelgen.densityfunction.DensityVolume;
import net.minecraft.world.level.levelgen.densityfunction.SamplerContext;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructureType;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;

public final class WharfStructure extends Structure {
    private static final MapCodec<WharfStructure> CODEC = simpleCodec(WharfStructure::new);
    public static final StructureType<WharfStructure> TYPE = () -> CODEC;

    private WharfStructure(StructureSettings settings) {
        super(settings);
    }

    @Override
    public StructureType<?> type() {
        return TYPE;
    }

    @Override
    protected Optional<GenerationStub> findGenerationPoint(GenerationContext context) {
        var q = context.chunkPos();
        if (!(context.chunkGenerator() instanceof NoiseBasedChunkGenerator generator)
                || !generator.stable(NoiseGeneratorSettings.END) || !(context.biomeSource() instanceof TheEndBiomeSource)
                || (long) q.x() * q.x() + (long) q.z() * q.z() < 10000) return Optional.empty();

        // The End resolves one biome per chunk. Leave a ring free of return gateways and chorus.
        for (int x = -1; x <= 2; x++) {
            for (int z = -1; z <= 2; z++) {
                var b = biome(context, q.x() + x, q.z() + z);
                if (b.is(Biomes.END_HIGHLANDS) || x >= 0 && x < 2 && z >= 0 && z < 2 && !context.validBiome().test(b))
                    return Optional.empty();
            }
        }

        // Sample the whole 2x2 window once. Vanilla End density > 0 is end stone, the rest is air.
        var settings = generator.generatorSettings().value();
        var volume = new DensityVolume(32, settings.noiseSettings().height(), 32, q.getMinBlockX(), 0, q.getMinBlockZ());
        var sampler = context.randomState().samplersWithContext(SamplerContext.EMPTY_UNCACHED);
        try (var data = sampler.get(settings.noiseRouter().finalDensity()).sampleVolume(volume)) {
            int[] heights = new int[32 * 32];
            for (int z = 0; z < 32; z++) {
                for (int x = 0; x < 32; x++) {
                    int y = volume.maxBlockY();
                    while (y > 0 && data.get(volume.indexUnchecked(x, y, z)) <= 0) y--;
                    heights[x + z * 32] = y;
                }
            }
            return choose(context, p -> heights[p.getX() - volume.minBlockX() + (p.getZ() - volume.minBlockZ()) * 32],
                    p -> data.get(volume.indexOfBlock(p.getX(), p.getY(), p.getZ())) > 0);
        }
    }

    private static Holder<Biome> biome(GenerationContext context, int x, int z) {
        return context.biomeResolver().getNoiseBiome(x * 4, 16, z * 4);
    }

    private static boolean clearOfIslands(GenerationContext context, WharfSite site) {
        // Small-island decoration reaches six blocks, biome zoom another two.
        var area = BoundingBox.fromCorners(site.at(0, -4), site.at(20, 18)).inflatedBy(8, 0, 8);
        return area.intersectingChunks().noneMatch(q -> biome(context, q.x(), q.z()).is(Biomes.SMALL_END_ISLANDS));
    }

    private static Optional<GenerationStub> choose(GenerationContext context, ToIntFunction<BlockPos> height,
            Predicate<BlockPos> stone) {
        int best = Integer.MAX_VALUE;
        WharfSite chosen = null;
        for (var turn : Rotation.values()) {
            var corner = StructureTemplate.getZeroPositionWithTransform(context.chunkPos().getWorldPosition(),
                    Mirror.NONE, turn, 32, 32);
            // Include four approach rows and the drop four blocks beyond the railing.
            for (int a = 0; a + 20 < 32; a++) {
                for (int b = 4; b + 22 < 32; b++) {
                    var origin = corner.offset(new BlockPos(a, 0, b).rotate(turn));
                    int y = height.applyAsInt(origin.offset(new BlockPos(12, 0, -1).rotate(turn)));
                    if (y < 45) continue;
                    var site = new WharfSite(origin.atY(y), turn);
                    int score = site.score(height, stone);
                    if (score >= 0 && score < best && clearOfIslands(context, site)) {
                        chosen = site;
                        best = score;
                    }
                }
            }
        }
        return Optional.ofNullable(chosen).map(site -> new GenerationStub(site.at(12, 0),
                builder -> builder.addPiece(new WharfPiece(site))));
    }
}
