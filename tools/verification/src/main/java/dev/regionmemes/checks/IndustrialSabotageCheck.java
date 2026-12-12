package dev.regionmemes.checks;

import dev.beatjap.battle.Battle;
import dev.beatjap.battle.BattleDemolition;
import dev.beatjap.battle.JapaneseBattles;
import dev.beatjap.soldier.FactionSoldier;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.tags.TagKey;
import net.minecraft.world.Container;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.item.PrimedTnt;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

final class IndustrialSabotageCheck {
    private static final TagKey<Block> MARKERS = TagKey.create(Registries.BLOCK,
            Identifier.fromNamespaceAndPath("beatjap", "development_markers"));
    private static final BlockPos SITE = new BlockPos(2, 1, 2);
    private static final BlockPos MACHINE = SITE.offset(9, 0, 0);
    private static final BlockPos BATTERY = MACHINE.south(5);
    private static final BlockPos FURNACE = SITE.offset(7, 0, 1);

    private IndustrialSabotageCheck() {}

    static void run(GameTestHelper test) {
        for (String name : List.of("steel_furnace", "machine_lathe", "ammo_press")) {
            test.assertTrue(block(name).defaultBlockState().is(MARKERS), name + " is missing from development_markers");
        }
        // The structure covers the arena and the southeast spawn sector. GameTest loads both before tick 0.
        for (var pos : BlockPos.betweenClosed(BlockPos.ZERO, new BlockPos(71, 0, 71))) test.setBlock(pos, Blocks.STONE);
        var level = test.getLevel();
        var battle = JapaneseBattles.start(level, test.absolutePos(SITE), 1);
        test.assertTrue(battle != null, "Could not spawn the sabotage wave");
        checkAttack(test, battle);
    }

    private static void checkAttack(GameTestHelper test, Battle battle) {
        var level = test.getLevel();
        var sapper = level.getEntitiesOfClass(FactionSoldier.class, new AABB(battle.target()).inflate(80),
                soldier -> battle.id().equals(soldier.getBattleId()) && soldier.isBattleSapper()).getFirst();
        sapper.snapTo(test.absoluteVec(Vec3.atBottomCenterOf(SITE.east(4))));
        var machine = block("steel_furnace");
        test.setBlock(MACHINE, machine);
        test.setBlock(BATTERY, block("battery_box"));
        var post = SITE.offset(6, 0, -1);
        test.setBlock(post, block("wire_post"));
        test.assertTrue(!BattleDemolition.isMachine(level, test.absolutePos(post)), "An unlinked post is not a target");
        test.setBlock(FURNACE, Blocks.FURNACE);
        var worker = test.spawnWithNoFreeWill(EntityTypes.VILLAGER, SITE.offset(5, 0, 1));
        var profession = ResourceKey.create(Registries.VILLAGER_PROFESSION,
                Identifier.fromNamespaceAndPath("beatjapgun", "arsenal_worker"));
        worker.setVillagerData(worker.getVillagerData().withProfession(level.registryAccess(), profession));
        var machinePos = test.absolutePos(MACHINE);
        var batteryPos = test.absolutePos(BATTERY);
        var furnace = (Container) level.getBlockEntity(machinePos);
        furnace.setItem(0, new ItemStack(Items.IRON_INGOT));
        var damaged = (BooleanProperty) machine.getStateDefinition().getProperty("damaged");
        var workerStart = worker.position();
        test.startSequence()
                .thenWaitUntil(() -> {
                    test.assertTrue(!level.getEntitiesOfClass(PrimedTnt.class, new AABB(batteryPos).inflate(2)).isEmpty(),
                            "The sapper did not plant TNT by the battery at " + batteryPos + " from " + sapper.position()
                                    + " with navigation target " + sapper.getNavigation().getTargetPos() + ", alive=" + sapper.isAlive()
                                    + ", ticking=" + level.isPositionEntityTicking(sapper.blockPosition())
                                    + ", worker leashed=" + worker.isLeashed());
                    test.assertTrue(worker.getLeashHolder() == null, "The sapper captured the closer worker before planting TNT");
                })
                .thenExecute(() -> test.assertTrue(level.getEntitiesOfClass(PrimedTnt.class, new AABB(machinePos).inflate(2)).isEmpty(),
                        "The battery should take priority over the nearer steel furnace"))
                .thenWaitUntil(() -> test.assertTrue(level.getBlockState(batteryPos).getValueOrElse(damaged, false)
                        && level.getBlockState(machinePos).getValueOrElse(damaged, false), "Both machines should be damaged in place"))
                .thenExecute(() -> {
                    test.assertTrue(level.getBlockEntity(machinePos) == furnace && furnace.getItem(0).is(Items.IRON_INGOT)
                            && !BattleDemolition.isMachine(level, machinePos), "Damage preserves the furnace and prevents retargeting");
                    test.assertItemEntityCountIs(machine.asItem(), MACHINE, 2, 0);
                    test.assertTrue(level.getBlockState(test.absolutePos(FURNACE)).is(Blocks.FURNACE),
                            "The charge broke the nearby vanilla furnace");
                })
                .thenWaitUntil(() -> test.assertTrue(worker.getLeashHolder() == sapper,
                        "The sapper did not capture the arsenal worker"))
                .thenWaitUntil(() -> test.assertTrue(worker.position().distanceToSqr(workerStart) > 1.0,
                        "The worker did not follow the withdrawing sapper"))
                .thenExecute(() -> sapper.kill(level))
                .thenWaitUntil(() -> test.assertTrue(worker.isAlive() && worker.getLeashHolder() == null,
                        "The worker was not freed when the attack was repelled: worker alive=" + worker.isAlive()
                                + ", worker ticking=" + level.isPositionEntityTicking(worker.blockPosition())
                                + ", sapper ticking=" + level.isPositionEntityTicking(sapper.blockPosition())
                                + ", sapper alive=" + sapper.isAlive()))
                .thenWaitUntil(() -> test.assertTrue(sapper.isRemoved(), "The defeated sapper was not removed"))
                .thenIdle(20)
                .thenExecute(() -> test.assertTrue(!JapaneseBattles.stop(level, battle), "The defeated battle was still active"))
                .thenSucceed();
    }

    private static Block block(String name) {
        return BuiltInRegistries.BLOCK.getOptional(Identifier.fromNamespaceAndPath("beatjapgun", name)).orElseThrow();
    }
}
