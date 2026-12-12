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
        // The GameTest grid grows east and south from the server spawn. Keep both settlements north of it.
        var origin = level.getRespawnData().pos().north(256);
        long seed = level.getSeed();
        var town = generate(level, "county_town", origin.offset(256, 0, 0), seed);
        var countyArsenal = piece(town, "arsenal/arsenal_county");
        helper.assertTrue(countyArsenal != null, "County town is missing its repair shop");
        helper.assertValueEqual(town.getPieces().size(), 6, "county pieces");
        place(level, town);
        assertBlock(helper, countyArsenal, 2, 2, SteelFurnaceBlock.BLOCK.get());
        assertBlock(helper, countyArsenal, 8, 2, MachineLathe.BLOCK.get());
        assertBlock(helper, countyArsenal, 2, 5, AmmoPressBlock.BLOCK.get());
        assertBlock(helper, countyArsenal, 8, 5, Armory.WORKSHOP.get());
        assertWorkers(helper, countyArsenal, 2);

        StructureStart large = null;
        boolean foundSmall = false;
        for (int i = 0; i < 32 && (large == null || !foundSmall); i++) {
            var village = generate(level, "rural_village", origin.offset(64, 0, 0), seed + i);
            if (piece(village, "rural/plaza_large") != null) {
                large = village;
            } else {
                helper.assertValueEqual(village.getPieces().size(), 3, "small village pieces");
                helper.assertTrue(piece(village, "arsenal/arsenal_village") == null, "Small village has a repair shop");
                foundSmall = true;
            }
        }
        helper.assertTrue(foundSmall && large != null, "Missing a rural village variant");
        var villageArsenal = piece(large, "arsenal/arsenal_village");
        helper.assertTrue(villageArsenal != null, "Large village is missing its repair shop");
        helper.assertValueEqual(large.getPieces().size(), 6, "large village pieces");
        place(level, large);
        assertBlock(helper, villageArsenal, 2, 2, MachineLathe.BLOCK.get());
        assertBlock(helper, villageArsenal, 4, 2, Armory.WORKSHOP.get());
        assertWorkers(helper, villageArsenal, 1);
        helper.succeed();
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
        return start.getPieces().stream().map(PoolElementStructurePiece.class::cast)
                .filter(piece -> piece.getElement() instanceof SinglePoolElement element
                        && id(template).equals(element.getTemplateLocation()))
                .findFirst().orElse(null);
    }

    private static void assertBlock(GameTestHelper helper, PoolElementStructurePiece piece, int x, int z, Block block) {
        var settings = new StructurePlaceSettings().setRotation(piece.getRotation());
        var pos = StructureTemplate.calculateRelativePosition(settings, new BlockPos(x, 1, z)).offset(piece.getPosition());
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
