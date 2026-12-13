package dev.beatjapgun.checks;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.AmmoPressBlock;
import dev.beatjapgun.industry.ArsenalWorker;
import dev.beatjapgun.industry.MachineLathe;
import dev.beatjapgun.industry.SteelFurnaceBlock;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.densityfunction.SamplerContext;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraft.world.level.levelgen.structure.pools.SinglePoolElement;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.phys.AABB;

final class ArsenalSettlementChecks {
    static void generate(GameTestHelper helper) {
        var level = helper.getLevel();
        // The GameTest grid grows east and south from the server spawn. Keep the settlements north of it.
        var origin = level.getRespawnData().pos().north(256);
        long seed = level.getSeed();
        var town = generate(level, "county_town", origin.offset(256, 0, 0), seed);
        var countyArsenal = piece(town, "arsenal/arsenal_county");
        helper.assertTrue(countyArsenal != null, "County town is missing its repair shop");
        helper.assertValueEqual(town.getPieces().stream().filter(PoolElementStructurePiece.class::isInstance).count(),
                17L, "county jigsaw pieces");
        place(level, town);
        helper.assertTrue(piece(town, "county/teahouse") != null && piece(town, "county/pawnshop") != null,
                "Both shops must fit alongside the repair shop");
        assertBlock(helper, countyArsenal, 5, 7, Blocks.SPRUCE_DOOR);
        for (int z = 8; z <= 11; z++) {
            assertBlock(helper, countyArsenal, 5, z, Blocks.AIR);
            assertBlock(helper, countyArsenal, new BlockPos(5, 2, z), Blocks.AIR);
        }
        assertBlock(helper, countyArsenal, new BlockPos(5, 0, 11), Blocks.POLISHED_ANDESITE);
        assertBlock(helper, countyArsenal, 2, 2, SteelFurnaceBlock.BLOCK.get());
        assertBlock(helper, countyArsenal, 8, 2, MachineLathe.BLOCK.get());
        assertBlock(helper, countyArsenal, 2, 5, AmmoPressBlock.BLOCK.get());
        assertBlock(helper, countyArsenal, 8, 5, Armory.WORKSHOP.get());
        assertWorkers(helper, countyArsenal, 2);

        StructureStart large = null, small = null;
        for (int i = 0; i < 32 && (large == null || small == null); i++) {
            var site = origin.offset(large == null && small == null ? 64 : -64, 0, 0);
            var village = generate(level, "rural_village", site, seed + i);
            if (large == null && piece(village, "rural/plaza_large") != null) {
                large = village;
            } else if (small == null && piece(village, "rural/plaza") != null) {
                small = village;
            }
        }
        helper.assertTrue(small != null && large != null, "Missing a rural village variant");
        helper.assertTrue(piece(small, "arsenal/arsenal_village") == null, "Small village has a repair shop");
        assertVillage(helper, small, 7);
        var villageArsenal = piece(large, "arsenal/arsenal_village");
        helper.assertTrue(villageArsenal != null, "Large village is missing its repair shop");
        assertVillage(helper, large, 8);
        assertBlock(helper, villageArsenal, new BlockPos(3, 0, 7), Blocks.DIRT_PATH);
        assertBlock(helper, villageArsenal, 3, 7, Blocks.AIR);
        assertBlock(helper, villageArsenal, 2, 2, MachineLathe.BLOCK.get());
        assertBlock(helper, villageArsenal, 4, 2, Armory.WORKSHOP.get());
        assertWorkers(helper, villageArsenal, 1);
        helper.succeed();
    }

    private static void assertVillage(GameTestHelper helper, StructureStart start, int expectedPieces) {
        helper.assertValueEqual(start.getPieces().size(), expectedPieces, "village pieces");
        place(helper.getLevel(), start);
        int homes = 0;
        for (var part : start.getPieces()) {
            var lot = (PoolElementStructurePiece) part;
            var name = ((SinglePoolElement) lot.getElement()).getTemplateLocation();
            if (!id("rural/house").equals(name) && !id("rural/weaver").equals(name)) continue;
            homes++;
            assertBlock(helper, lot, new BlockPos(6, 2, 14), Blocks.DIRT_PATH);
            var residents = helper.getLevel().getEntitiesOfClass(Villager.class, AABB.of(lot.getBoundingBox()));
            helper.assertValueEqual(residents.size(), 2, "ordinary residents per courtyard");
        }
        helper.assertValueEqual(homes, 3, "residential courtyards");
    }

    private static StructureStart generate(ServerLevel level, String name, BlockPos pos, long seed) {
        var registries = level.registryAccess();
        var structure = registries.lookupOrThrow(Registries.STRUCTURE).get(id(name)).orElseThrow();
        var generator = level.getChunkSource().getGenerator();
        var state = level.getChunkSource().randomState();
        return structure.value().generate(structure, level.dimension(), registries, generator, generator.getBiomeSource(),
                state.createClimateSampler(SamplerContext.EMPTY_UNCACHED), state, level.getStructureTemplateManager(),
                seed, ChunkPos.containing(pos), 0, level, biome -> true);
    }

    private static void place(ServerLevel level, StructureStart start) {
        var chunks = start.getBoundingBox().intersectingChunks().toList();
        chunks.forEach(chunk -> level.getChunk(chunk.x(), chunk.z()));
        var generator = level.getChunkSource().getGenerator();
        for (var chunk : chunks) {
            var clip = new BoundingBox(chunk.getMinBlockX(), level.getMinY(), chunk.getMinBlockZ(),
                    chunk.getMaxBlockX(), level.getMaxY() + 1, chunk.getMaxBlockZ());
            start.placeInChunk(level, level.structureManager(), generator, level.getRandom(), clip, chunk);
        }
    }

    private static PoolElementStructurePiece piece(StructureStart start, String template) {
        return start.getPieces().stream().filter(PoolElementStructurePiece.class::isInstance)
                .map(PoolElementStructurePiece.class::cast)
                .filter(piece -> piece.getElement() instanceof SinglePoolElement element
                        && id(template).equals(element.getTemplateLocation()))
                .findFirst().orElse(null);
    }

    private static void assertBlock(GameTestHelper helper, PoolElementStructurePiece piece, int x, int z, Block block) {
        assertBlock(helper, piece, new BlockPos(x, 1, z), block);
    }

    private static void assertBlock(GameTestHelper helper, PoolElementStructurePiece piece, BlockPos local, Block block) {
        var settings = new StructurePlaceSettings().setRotation(piece.getRotation());
        var pos = StructureTemplate.calculateRelativePosition(settings, local).offset(piece.getPosition());
        helper.assertTrue(helper.getLevel().getBlockState(pos).is(block), "Missing " + block + " at " + pos);
    }

    private static void assertWorkers(GameTestHelper helper, PoolElementStructurePiece piece, int expected) {
        var villagers = helper.getLevel().getEntitiesOfClass(Villager.class, AABB.of(piece.getBoundingBox()));
        helper.assertValueEqual(villagers.size(), expected, "repair shop villagers");
        for (var villager : villagers) {
            helper.assertTrue(villager.getVillagerData().profession().is(ArsenalWorker.PROFESSION), "Expected an arsenal worker");
        }
    }

    private static Identifier id(String name) {
        return Identifier.fromNamespaceAndPath("beatjap_world", name);
    }
}
