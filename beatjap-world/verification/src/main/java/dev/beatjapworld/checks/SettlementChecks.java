package dev.beatjapworld.checks;

import com.mojang.logging.LogUtils;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Vec3i;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.densityfunction.SamplerContext;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraft.world.level.levelgen.structure.pools.SinglePoolElement;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;

final class SettlementChecks {
    static void generate(GameTestHelper helper) {
        var level = helper.getLevel();
        var origin = helper.absolutePos(BlockPos.ZERO);
        var rural = place(helper, "rural_village", origin.offset(64, 0, 0));
        helper.assertValueEqual(rural.getPieces().size(), 3, "rural piece count");
        assertMarker(helper, rural, "rural/plaza", new BlockPos(4, 0, 4), Blocks.POLISHED_ANDESITE);
        assertMarker(helper, rural, "rural/house", new BlockPos(2, 3, 2), Blocks.BRICKS);
        var road = markerPos(piece(rural, "rural/road"), new BlockPos(4, 0, 1));
        int roadY = level.getHeight(Heightmap.Types.WORLD_SURFACE, road.getX(), road.getZ()) - 1;
        assertBlock(helper, road.atY(roadY), Blocks.DIRT_PATH);

        var town = place(helper, "county_town", origin.offset(256, 0, 0));
        helper.assertValueEqual(town.getPieces().size(), 5, "county piece count");
        var wallBounds = piece(town, "county/walls").getBoundingBox();
        for (var corner : wallCorners(wallBounds)) assertBlock(helper, corner, Blocks.STONE_BRICKS);
        assertMarker(helper, town, "county/house", new BlockPos(2, 3, 2), Blocks.DARK_OAK_PLANKS);

        var city = place(helper, "city", origin.offset(512, 0, 0));
        helper.assertValueInBetween(25, city.getPieces().size(), 49, "city piece count");
        for (var piece : city.getPieces()) {
            assertBlock(helper, markerPos((PoolElementStructurePiece) piece, new BlockPos(15, 1, 15)), Blocks.BRICKS);
        }

        var template = level.getStructureTemplateManager().get(id("county/walls")).orElseThrow();
        helper.assertValueEqual(template.getSize(), new Vec3i(96, 5, 96), "single county template size");
        var rawOrigin = origin.offset(256, 24, 160);
        template.getBoundingBox(new StructurePlaceSettings(), rawOrigin).intersectingChunks()
                .forEach(chunk -> level.getChunk(chunk.x(), chunk.z()));
        helper.assertTrue(template.placeInWorld(level, rawOrigin, rawOrigin, new StructurePlaceSettings(),
                RandomSource.create(5023), Block.UPDATE_CLIENTS), "Could not place county template directly");
        for (var corner : wallCorners(template.getBoundingBox(new StructurePlaceSettings(), rawOrigin))) {
            assertBlock(helper, corner, Blocks.STONE_BRICKS);
        }

        LogUtils.getLogger().info("Settlement pieces: rural={} county={} city={}; raw county template 96x5x96, four corners placed",
                rural.getPieces().size(), town.getPieces().size(), city.getPieces().size());
        helper.succeed();
    }

    private static StructureStart place(GameTestHelper helper, String name, BlockPos pos) {
        // Same generation and per-chunk placement as /place structure, retaining the pieces for assertions.
        var level = helper.getLevel();
        var registries = level.registryAccess();
        var holder = registries.lookupOrThrow(Registries.STRUCTURE).get(id(name)).orElseThrow();
        var generator = level.getChunkSource().getGenerator();
        var state = level.getChunkSource().randomState();
        var start = holder.value().generate(holder, level.dimension(), registries, generator, generator.getBiomeSource(),
                state.createClimateSampler(SamplerContext.EMPTY_UNCACHED), state, level.getStructureTemplateManager(),
                level.getSeed(), ChunkPos.containing(pos), 0, level, biome -> true);
        helper.assertTrue(start.isValid(), "Failed to generate " + name);
        var chunks = start.getBoundingBox().intersectingChunks().toList();
        chunks.forEach(chunk -> level.getChunk(chunk.x(), chunk.z()));
        for (var chunk : chunks) {
            var clip = new BoundingBox(chunk.getMinBlockX(), level.getMinY(), chunk.getMinBlockZ(),
                    chunk.getMaxBlockX(), level.getMaxY() + 1, chunk.getMaxBlockZ());
            start.placeInChunk(level, level.structureManager(), generator, level.getRandom(), clip, chunk);
        }
        return start;
    }

    static Identifier id(String name) {
        return Identifier.fromNamespaceAndPath("beatjap_world", name);
    }

    static PoolElementStructurePiece piece(StructureStart start, String template) {
        return start.getPieces().stream().map(PoolElementStructurePiece.class::cast)
                .filter(piece -> piece.getElement() instanceof SinglePoolElement element
                        && id(template).equals(element.getTemplateLocation()))
                .findFirst().orElseThrow(() -> new IllegalStateException("Missing piece " + template));
    }

    static BlockPos[] wallCorners(BoundingBox box) {
        int y = box.maxY();
        return new BlockPos[]{
                new BlockPos(box.minX(), y, box.minZ()), new BlockPos(box.minX(), y, box.maxZ()),
                new BlockPos(box.maxX(), y, box.minZ()), new BlockPos(box.maxX(), y, box.maxZ())
        };
    }

    private static void assertMarker(GameTestHelper helper, StructureStart start, String template,
                                     BlockPos local, Block block) {
        assertBlock(helper, markerPos(piece(start, template), local), block);
    }

    private static BlockPos markerPos(PoolElementStructurePiece piece, BlockPos local) {
        var settings = new StructurePlaceSettings().setRotation(piece.getRotation());
        return StructureTemplate.calculateRelativePosition(settings, local).offset(piece.getPosition());
    }

    private static void assertBlock(GameTestHelper helper, BlockPos pos, Block block) {
        ServerLevel level = helper.getLevel();
        helper.assertTrue(level.getBlockState(pos).is(block), "Expected " + block + " at " + pos);
    }
}
