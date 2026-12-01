package dev.regionmemes.checks;

import dev.beatjap.battle.Battle;
import dev.beatjap.battle.JapaneseBattles;
import dev.beatjap.soldier.FactionSoldier;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.item.PrimedTnt;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

final class IndustrialSabotageCheck {
    private static final TagKey<Block> MARKERS = TagKey.create(Registries.BLOCK,
            Identifier.fromNamespaceAndPath("beatjap", "development_markers"));
    // Keep this battle out of the naming test's site history.
    private static final BlockPos ARENA = new BlockPos(256, 0, 0);
    private static final BlockPos SITE = ARENA.offset(1, 1, 2);
    private static final BlockPos MACHINE = ARENA.offset(10, 1, 2);
    private static final BlockPos FURNACE = ARENA.offset(8, 1, 3);

    private IndustrialSabotageCheck() {}

    static void run(GameTestHelper test) {
        for (String name : List.of("steel_furnace", "machine_lathe", "ammo_press")) {
            test.assertTrue(block(name).defaultBlockState().is(MARKERS), name + " is missing from development_markers");
        }
        var observer = test.makeMockServerPlayerInLevel();
        observer.snapTo(test.absoluteVec(Vec3.atBottomCenterOf(SITE)));
        var level = test.getLevel();
        var arena = ChunkPos.rangeClosed(ChunkPos.containing(test.absolutePos(ARENA)),
                ChunkPos.containing(test.absolutePos(ARENA.offset(22, 0, 6)))).toList();
        for (var chunk : arena) {
            level.setChunkForced(chunk.x(), chunk.z(), true);
        }
        var target = test.absolutePos(SITE);
        var ring = ChunkPos.rangeClosed(ChunkPos.containing(target.offset(48, 0, -16)),
                ChunkPos.containing(target.offset(80, 0, 16))).toList();
        for (var chunk : ring) {
            level.setChunkForced(chunk.x(), chunk.z(), true);
        }
        var battle = new Battle[1];
        test.startSequence()
                .thenWaitUntil(() -> test.assertTrue(arena.stream()
                        .allMatch(chunk -> level.isPositionTickingWithEntitiesLoaded(chunk.pack())),
                        "Sabotage arena did not become entity-ticking"))
                .thenWaitUntil(() -> {
                    battle[0] = JapaneseBattles.start(level, target, 1);
                    test.assertTrue(battle[0] != null, "Could not spawn the sabotage wave");
                })
                .thenExecute(() -> checkAttack(test, battle[0], observer));
    }

    private static void checkAttack(GameTestHelper test, Battle battle, ServerPlayer observer) {
        var level = test.getLevel();
        var sapper = level.getEntitiesOfClass(FactionSoldier.class, new AABB(battle.target()).inflate(80),
                soldier -> battle.id().equals(soldier.getBattleId()) && soldier.isBattleSapper()).getFirst();
        for (int x = 0; x <= 22; x++) {
            for (int z = 0; z <= 6; z++) test.setBlock(ARENA.offset(x, 0, z), Blocks.STONE);
        }
        sapper.snapTo(test.absoluteVec(Vec3.atBottomCenterOf(ARENA.offset(5, 1, 2))));
        var machine = block("steel_furnace");
        test.setBlock(MACHINE, machine);
        test.setBlock(FURNACE, Blocks.FURNACE);
        var worker = test.spawnWithNoFreeWill(EntityTypes.VILLAGER, ARENA.offset(6, 1, 3));
        var profession = ResourceKey.create(Registries.VILLAGER_PROFESSION,
                Identifier.fromNamespaceAndPath("beatjapgun", "arsenal_worker"));
        worker.setVillagerData(worker.getVillagerData().withProfession(level.registryAccess(), profession));
        var machinePos = test.absolutePos(MACHINE);
        var workerStart = worker.position();
        test.startSequence()
                .thenWaitUntil(() -> {
                    test.assertTrue(!level.getEntitiesOfClass(PrimedTnt.class, new AABB(machinePos).inflate(2)).isEmpty(),
                            "The sapper did not plant TNT by the machine at " + machinePos + " from " + sapper.position()
                                    + " with navigation target " + sapper.getNavigation().getTargetPos() + ", alive=" + sapper.isAlive()
                                    + ", ticking=" + level.isPositionTickingWithEntitiesLoaded(ChunkPos.containing(sapper.blockPosition()).pack())
                                    + ", worker leashed=" + worker.isLeashed());
                    test.assertTrue(worker.getLeashHolder() == null, "The sapper captured the closer worker before planting TNT");
                })
                .thenWaitUntil(() -> test.assertTrue(level.getBlockState(machinePos).isAir(), "The charge did not break the machine"))
                .thenExecute(() -> {
                    test.assertItemEntityCountIs(machine.asItem(), MACHINE, 2, 1);
                    test.assertTrue(level.getBlockState(test.absolutePos(FURNACE)).is(Blocks.FURNACE),
                            "The charge broke the nearby vanilla furnace");
                })
                .thenWaitUntil(() -> test.assertTrue(worker.getLeashHolder() == sapper,
                        "The sapper did not capture the arsenal worker"))
                .thenWaitUntil(() -> test.assertTrue(worker.position().distanceToSqr(workerStart) > 1.0,
                        "The worker did not follow the withdrawing sapper"))
                .thenExecute(() -> sapper.kill(level))
                .thenWaitUntil(() -> test.assertTrue(worker.isAlive() && worker.getLeashHolder() == null,
                        "The worker was not freed when the attack was repelled"))
                .thenWaitUntil(() -> test.assertTrue(sapper.isRemoved(), "The defeated sapper was not removed"))
                .thenIdle(20)
                .thenExecute(() -> {
                    worker.discard();
                    level.getServer().getPlayerList().remove(observer);
                    test.assertTrue(!JapaneseBattles.stop(level, battle), "The defeated battle was still active");
                })
                .thenSucceed();
    }

    private static Block block(String name) {
        return BuiltInRegistries.BLOCK.getOptional(Identifier.fromNamespaceAndPath("beatjapgun", name)).orElseThrow();
    }
}
