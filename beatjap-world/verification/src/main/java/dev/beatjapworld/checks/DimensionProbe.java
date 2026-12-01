package dev.beatjapworld.checks;

import com.mojang.logging.LogUtils;
import net.minecraft.commands.CommandSource;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.contents.TranslatableContents;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.biome.FixedBiomeSource;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.levelgen.Beardifier;
import net.minecraft.world.level.levelgen.densityfunction.SamplerContext;
import net.minecraft.world.level.levelgen.structure.TerrainAdjustment;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import org.slf4j.Logger;

import java.util.List;
import java.util.concurrent.atomic.AtomicReference;

final class DimensionProbe {
    private static final Logger LOGGER = LogUtils.getLogger();
    private final String mode;

    DimensionProbe(String mode) {
        this.mode = mode;
    }

    void onServerStarted(ServerStartedEvent event) {
        var server = event.getServer();
        try {
            if (!server.getPackRepository().getSelectedIds().contains("file/" + mode)) {
                throw new IllegalStateException("Probe pack is inactive: " + mode);
            }
            var nether = server.getLevel(Level.NETHER);
            var generator = nether.getChunkSource().getGenerator();
            var source = generator.getBiomeSource();
            var biomes = source.possibleBiomes().stream()
                    .map(biome -> biome.unwrapKey().orElseThrow().identifier().toString()).sorted().toList();
            boolean replaced = source instanceof FixedBiomeSource && biomes.equals(List.of("minecraft:basalt_deltas"));
            LOGGER.info("Nether probe {}: generator={}, source={}, biomes={}, replaced={}",
                    mode, generator.getClass().getSimpleName(), source.getClass().getSimpleName(), biomes, replaced);
            if (mode.equals("world_preset")) {
                locate(server, "rural_village");
                var county = locate(server, "county_town");
                locate(server, "city");
                checkNaturalCounty(server, county);
            }
            LOGGER.info("Dimension probe {} complete", mode);
        } finally {
            server.halt(false);
        }
    }

    private static BlockPos locate(MinecraftServer server, String name) {
        var result = new AtomicReference<BlockPos>();
        var source = new CommandSource() {
            @Override
            public void sendSystemMessage(Component message) {
                LOGGER.info("{}", message.getString());
                if (message.getContents() instanceof TranslatableContents contents
                        && contents.getKey().equals("commands.locate.structure.success")) {
                    // The brackets wrap a chat.coordinates component with x, y and z arguments.
                    var bracketed = (Component) contents.getArgs()[1];
                    var coordinates = (Component) ((TranslatableContents) bracketed.getContents()).getArgs()[0];
                    var args = ((TranslatableContents) coordinates.getContents()).getArgs();
                    result.set(new BlockPos((int) args[0], 0, (int) args[2]));
                }
            }

            @Override
            public boolean acceptsSuccess() { return true; }

            @Override
            public boolean acceptsFailure() { return true; }

            @Override
            public boolean shouldInformAdmins() { return false; }
        };
        var stack = server.createCommandSourceStack().withSource(source).withPosition(new Vec3(0, 64, 0));
        server.getCommands().performPrefixedCommand(stack, "locate structure " + SettlementChecks.id(name));
        var pos = result.get();
        if (pos == null) throw new IllegalStateException("Could not locate " + name);
        return pos;
    }

    private static void checkNaturalCounty(MinecraftServer server, BlockPos located) {
        var level = server.overworld();
        var structure = level.registryAccess().lookupOrThrow(Registries.STRUCTURE)
                .get(SettlementChecks.id("county_town")).orElseThrow().value();
        var startChunk = ChunkPos.containing(located);
        var start = level.getChunk(startChunk.x(), startChunk.z(), ChunkStatus.STRUCTURE_STARTS)
                .getStartForStructure(structure);
        if (start == null || !start.isValid() || structure.terrainAdaptation() != TerrainAdjustment.BEARD_BOX) {
            throw new IllegalStateException("Missing natural county start with beard_box at " + startChunk);
        }
        var box = SettlementChecks.piece(start, "county/walls").getBoundingBox();
        var sample = box.getCenter().atY(box.minY() - 2);
        var chunk = ChunkPos.containing(sample);
        level.getChunk(chunk.x(), chunk.z(), ChunkStatus.TERRAIN);
        float beardDensity = Beardifier.forStructuresInChunk(level.structureManager(), chunk)
                .sampleValue(SamplerContext.EMPTY_UNCACHED, sample.getX(), sample.getY(), sample.getZ());
        if (!(beardDensity > 0)) throw new IllegalStateException("Missing county ground fill density at " + sample);

        for (var corner : SettlementChecks.wallCorners(box)) {
            var cornerChunk = ChunkPos.containing(corner);
            if (!level.getChunk(cornerChunk.x(), cornerChunk.z()).getBlockState(corner).is(Blocks.STONE_BRICKS)) {
                throw new IllegalStateException("Missing naturally generated county wall corner at " + corner);
            }
        }
        LOGGER.info("Natural county: {}x{} walls, four corners placed, beard_box ground density {} at {}",
                box.getXSpan(), box.getZSpan(), beardDensity, sample.toShortString());
    }
}
