package dev.beatjapworld.checks;

import com.mojang.logging.LogUtils;
import java.util.HashSet;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Vec3i;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.entity.npc.villager.VillagerProfession;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.BedBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.properties.BedPart;
import net.minecraft.world.level.chunk.ChunkGeneratorStructureState;
import net.minecraft.world.level.levelgen.densityfunction.SamplerContext;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.BuiltinStructureSets;
import net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraft.world.level.levelgen.structure.pools.SinglePoolElement;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.phys.AABB;

final class SettlementChecks {
    static void generate(GameTestHelper helper) {
        var level = helper.getLevel();
        var sets = level.registryAccess().lookupOrThrow(Registries.STRUCTURE_SET);
        var chunks = level.getChunkSource();
        var state = ChunkGeneratorStructureState.createForNormal(chunks.randomState(), 5023L, new ChunkPos(0, 0),
                chunks.getGenerator().getBiomeSource(), sets);
        var villages = sets.getOrThrow(BuiltinStructureSets.VILLAGES).value().placement();
        // Rural candidates at city distances 11 and 12, then one at county distance 10.
        helper.assertTrue(!villages.isStructureChunk(state, -14, -139) && villages.isStructureChunk(state, 55, 37)
                && !villages.isStructureChunk(state, -10, -45), "Rural exclusion boundaries changed for seed 5023");

        var origin = helper.absolutePos(BlockPos.ZERO);
        var rural = place(helper, "rural_village", origin.offset(64, 0, 0));
        helper.assertValueEqual(rural.getPieces().size(), 7, "rural piece count");
        assertMarker(helper, rural, "rural/plaza", new BlockPos(1, 2, 1), Blocks.BELL);
        int farms = 0, weavers = 0;
        for (var part : rural.getPieces()) {
            var lot = (PoolElementStructurePiece) part;
            var name = ((SinglePoolElement) lot.getElement()).getTemplateLocation();
            if (id("rural/house").equals(name)) {
                assertCourtyard(helper, lot, Blocks.COMPOSTER, 3, 9);
                farms++;
            } else if (id("rural/weaver").equals(name)) {
                assertCourtyard(helper, lot, Blocks.LOOM, 3, 6, 9);
                weavers++;
            }
        }
        helper.assertValueEqual(farms, 2, "farm courtyards");
        helper.assertValueEqual(weavers, 1, "weaver courtyards");

        var town = place(helper, "county_town", origin.offset(256, 0, 0));
        helper.assertValueEqual(town.getPieces().size(), 17 + 4, "county with four exits");
        var countyStart = town.getChunkPos();
        helper.assertTrue(town.getBoundingBox().intersectingChunks().allMatch(c ->
                Math.abs(c.x() - countyStart.x()) <= 8 && Math.abs(c.z() - countyStart.z()) <= 8),
                "County exits extend beyond the structure reference range");
        var wallBounds = piece(town, "county/walls").getBoundingBox();
        for (var corner : wallCorners(wallBounds)) assertBlock(helper, corner, Blocks.STONE_BRICKS);
        var streetOrigin = new BlockPos(wallBounds.minX(), wallBounds.minY(), wallBounds.minZ());
        assertCrossroads(helper, streetOrigin, 96, Blocks.POLISHED_ANDESITE);
        assertMarker(helper, town, "county/house", new BlockPos(5, 1, 6), Blocks.SPRUCE_DOOR);
        assertMarker(helper, town, "county/court", new BlockPos(7, 1, 2), Blocks.BED.blue());
        assertMarker(helper, town, "county/teahouse", new BlockPos(6, 1, 3), Blocks.BARREL);
        assertMarker(helper, town, "county/pawnshop", new BlockPos(8, 1, 4), Blocks.LECTERN);
        assertMarker(helper, town, "county/drum_tower", new BlockPos(5, 3, 6), Blocks.BONE_BLOCK);
        assertMarker(helper, town, "county/yamen", new BlockPos(5, 4, 10), Blocks.BIRCH_WALL_SIGN);
        var residents = level.getEntitiesOfClass(Villager.class, AABB.of(wallBounds));
        helper.assertValueEqual(residents.size(), 11, "county residents");
        helper.assertTrue(residents.stream().allMatch(v -> !v.isBaby() && v.getVillagerData().profession().is(VillagerProfession.NONE)),
                "Expected adults without preset jobs");

        var city = place(helper, "city", origin.offset(512, 0, 0));
        helper.assertValueInBetween(25, city.getPieces().size(), 49, "city piece count");
        assertCity(helper, city);

        var template = level.getStructureTemplateManager().get(id("county/walls")).orElseThrow();
        helper.assertValueEqual(template.getSize(), new Vec3i(96, 8, 96), "single county template size");
        var rawOrigin = origin.offset(256, 24, 160);
        template.getBoundingBox(new StructurePlaceSettings(), rawOrigin).intersectingChunks()
                .forEach(chunk -> level.getChunk(chunk.x(), chunk.z()));
        helper.assertTrue(template.placeInWorld(level, rawOrigin, rawOrigin, new StructurePlaceSettings(),
                RandomSource.create(5023), Block.UPDATE_CLIENTS), "Could not place county template directly");
        for (var corner : wallCorners(template.getBoundingBox(new StructurePlaceSettings(), rawOrigin))) {
            assertBlock(helper, corner, Blocks.STONE_BRICKS);
        }

        LogUtils.getLogger().info("Settlement pieces: rural={} county={} city={}; raw county template 96x8x96, four corners placed",
                rural.getPieces().size(), town.getPieces().size(), city.getPieces().size());
        helper.succeed();
    }

    private static void assertCity(GameTestHelper helper, StructureStart city) {
        var level = helper.getLevel();
        var start = city.getChunkPos();
        helper.assertTrue(city.getBoundingBox().intersectingChunks().allMatch(c ->
                Math.abs(c.x() - start.x()) <= 8 && Math.abs(c.z() - start.z()) <= 8),
                "City extends beyond the structure reference range");
        var origins = new HashSet<BlockPos>();
        int shops = 0, homes = 0;
        for (var part : city.getPieces()) {
            var lot = (PoolElementStructurePiece) part;
            var name = ((SinglePoolElement) lot.getElement()).getTemplateLocation();
            var box = lot.getBoundingBox();
            var nw = new BlockPos(box.minX(), box.minY(), box.minZ());
            if (origins.isEmpty()) {
                helper.assertValueEqual(name, id("city/customs_clock"), "city start");
                assertBed(helper, markerPos(lot, new BlockPos(5, 1, 2)));
            } else {
                // Each new street meets an earlier one at the same height with three shared lanes.
                helper.assertTrue(origins.contains(nw.offset(32, 0, -1)) || origins.contains(nw.offset(-32, 0, 1))
                        || origins.contains(nw.offset(1, 0, 32)) || origins.contains(nw.offset(-1, 0, -32)),
                        "Disconnected city block " + nw);
                if (name.equals(id("city/corner_shops"))) {
                    shops++;
                    assertBed(helper, markerPos(lot, new BlockPos(9, 1, 4)));
                } else if (name.equals(id("city/lane_houses"))) {
                    homes++;
                    assertBed(helper, markerPos(lot, new BlockPos(24, 1, 11)));
                } else {
                    helper.assertValueEqual(name, id("city/lane_houses_empty"), "unexpected city block");
                }
            }
            origins.add(nw);
            assertCrossroads(helper, nw, 32, Blocks.SMOOTH_STONE);
        }
        helper.assertTrue(shops > 0 && homes > 0, "Missing bookshop or inhabited lane");
        var residents = level.getEntitiesOfClass(Villager.class, AABB.of(city.getBoundingBox()));
        helper.assertValueEqual(residents.size(), 1 + shops + homes, "city residents");
        helper.assertTrue(residents.stream().allMatch(v -> !v.isBaby() && v.getVillagerData().profession().is(VillagerProfession.NONE)),
                "Expected city adults without preset jobs");
    }

    // Walk both streets and check the full four-block width at every exit.
    private static void assertCrossroads(GameTestHelper helper, BlockPos origin, int width, Block paving) {
        int middle = width / 2 - 1;
        for (int i = 1; i < width - 1; i++) {
            assertStreet(helper, origin.offset(i, 0, middle), paving);
            assertStreet(helper, origin.offset(middle, 0, i), paving);
        }
        for (int end : new int[]{0, width - 1}) {
            for (int lane = middle - 1; lane <= middle + 2; lane++) {
                assertStreet(helper, origin.offset(end, 0, lane), paving);
                assertStreet(helper, origin.offset(lane, 0, end), paving);
            }
        }
    }

    private static void assertStreet(GameTestHelper helper, BlockPos floor, Block paving) {
        var level = helper.getLevel();
        helper.assertTrue(level.getBlockState(floor).is(paving)
                && level.isEmptyBlock(floor.above()) && level.isEmptyBlock(floor.above(2)) && level.isEmptyBlock(floor.above(3)),
                "Missing or obstructed street at " + floor);
    }

    private static void assertBed(GameTestHelper helper, BlockPos foot) {
        var level = helper.getLevel();
        var state = level.getBlockState(foot);
        helper.assertTrue(state.getBlock() instanceof BedBlock && state.getValue(BedBlock.PART) == BedPart.FOOT,
                "Missing bed foot " + foot);
        var head = foot.relative(state.getValue(BedBlock.FACING));
        helper.assertTrue(level.getBlockState(head) == state.setValue(BedBlock.PART, BedPart.HEAD), "Broken bed " + head);
    }

    private static void assertCourtyard(GameTestHelper helper, PoolElementStructurePiece lot, Block job, int... beds) {
        var level = helper.getLevel();
        // On the flat test world the path runs level from the door through the gate to the plaza edge.
        for (int z = 7; z <= 19; z++) {
            var path = markerPos(lot, new BlockPos(6, 2, z));
            assertBlock(helper, path, Blocks.DIRT_PATH);
            helper.assertTrue(level.isEmptyBlock(path.above()) && level.isEmptyBlock(path.above(2)), "Blocked path " + path);
        }
        var door = markerPos(lot, new BlockPos(6, 3, 6));
        assertBlock(helper, door, Blocks.SPRUCE_DOOR);
        assertBlock(helper, door.above(), Blocks.SPRUCE_DOOR);
        assertBlock(helper, markerPos(lot, new BlockPos(9, 3, 9)), job);
        for (int x : beds) {
            assertBed(helper, markerPos(lot, new BlockPos(x, 3, 3)));
        }
        var residents = level.getEntitiesOfClass(Villager.class, AABB.of(lot.getBoundingBox()));
        helper.assertValueEqual(residents.size(), 2, "courtyard residents");
        for (var v : residents) {
            helper.assertTrue(!v.isBaby() && v.getVillagerData().profession().is(VillagerProfession.NONE),
                    "Expected an adult without a preset job");
        }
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
        return start.getPieces().stream().filter(PoolElementStructurePiece.class::isInstance)
                .map(PoolElementStructurePiece.class::cast)
                .filter(piece -> piece.getElement() instanceof SinglePoolElement element
                        && id(template).equals(element.getTemplateLocation()))
                .findFirst().orElseThrow(() -> new IllegalStateException("Missing piece " + template));
    }

    static BlockPos[] wallCorners(BoundingBox box) {
        int y = box.minY() + 4;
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
