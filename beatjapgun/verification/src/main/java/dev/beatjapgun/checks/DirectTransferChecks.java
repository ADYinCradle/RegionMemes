package dev.beatjapgun.checks;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.SteelFurnaceBlock;
import dev.beatjapgun.industry.SteelFurnaceBlockEntity;
import dev.beatjapgun.power.PoweredMachineBlock;
import dev.beatjapgun.power.io.FaceMode;
import dev.beatjapgun.power.processor.ProcessorBlock;
import dev.beatjapgun.power.processor.ProcessorBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BarrelBlockEntity;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.block.entity.HopperBlockEntity;

final class DirectTransferChecks {
    private static final BlockPos SITE = new BlockPos(3, 2, 2);

    static void chain(GameTestHelper test) {
        test.setBlock(SITE, SteelFurnaceBlock.BLOCK.get());
        test.setBlock(SITE.below(), ProcessorBlock.VEHICLE_PART_PRESS.get());
        test.setBlock(SITE.above(), Blocks.CHEST);
        test.setBlock(SITE.east(), Blocks.BARREL);
        var furnace = test.getBlockEntity(SITE, SteelFurnaceBlockEntity.class);
        var press = test.getBlockEntity(SITE.below(), ProcessorBlockEntity.class);
        var top = test.getBlockEntity(SITE.above(), ChestBlockEntity.class);
        var fuel = test.getBlockEntity(SITE.east(), BarrelBlockEntity.class);
        top.setItem(0, new ItemStack(Items.IRON_INGOT, 4));
        top.setItem(1, new ItemStack(Items.COAL, 5));
        fuel.setItem(0, new ItemStack(Items.OAK_PLANKS, 3));
        furnace.setItem(SteelFurnaceBlockEntity.OUTPUT, Armory.STEEL_INGOT.toStack(7));
        press.setItem(0, Armory.STEEL_INGOT.toStack(63));
        var steel = Armory.STEEL_INGOT.get();
        test.startSequence()
                .thenWaitUntil(() -> test.assertTrue(press.countItem(steel) == 64, "Default bottom pushes into the top"))
                .thenExecute(() -> {
                    test.assertTrue(furnace.countItem(steel) == 6 && top.countItem(Items.COAL) == 5,
                            "Only one ingot fits and only one input stack moves per interval");
                    press.clearContent();
                    press.itemFaces().set(Direction.UP, FaceMode.OFF);
                })
                .thenExecuteAfter(10, () -> {
                    test.assertTrue(press.isEmpty(), "Closing the cached receiving face blocks transfer");
                    press.itemFaces().set(Direction.UP, FaceMode.OUTPUT);
                })
                .thenExecuteAfter(10, () -> {
                    test.assertTrue(press.isEmpty() && top.isEmpty() && fuel.isEmpty()
                            && furnace.getItem(SteelFurnaceBlockEntity.INPUT_RIGHT).is(Items.COAL)
                            && furnace.getItem(SteelFurnaceBlockEntity.FUEL).is(Items.OAK_PLANKS),
                            "Output to output is blocked while top materials and side fuel still enter");
                    press.itemFaces().set(Direction.UP, FaceMode.BOTH);
                })
                .thenExecuteAfter(39, () -> test.assertTrue(press.isEmpty() && furnace.countItem(steel) == 6,
                        "An open downstream machine never pulls during upstream backoff"))
                .thenExecuteAfter(1, () -> test.assertTrue(press.countItem(steel) == 6 && furnace.countItem(steel) == 0,
                        "The next upstream push reaches the unpowered press"))
                .thenSucceed();
    }

    static void backoff(GameTestHelper test) {
        test.setBlock(SITE, ProcessorBlock.ARC_FURNACE.get());
        test.setBlock(SITE.above(), Blocks.HOPPER);
        test.setBlock(SITE.north(), Blocks.REDSTONE_BLOCK);
        test.setBlock(SITE.west(), Blocks.BARREL);
        test.setBlock(SITE.east(), Blocks.CHEST);
        var arc = test.getBlockEntity(SITE, ProcessorBlockEntity.class);
        var hopper = test.getBlockEntity(SITE.above(), HopperBlockEntity.class);
        var barrel = test.getBlockEntity(SITE.west(), BarrelBlockEntity.class);
        var chest = test.getBlockEntity(SITE.east(), ChestBlockEntity.class);
        ProcessorChecks.charge(arc, 6000);
        arc.itemFaces().set(test.getAbsoluteDirection(Direction.WEST), FaceMode.INPUT);
        arc.setItem(arc.kind.output, Armory.STEEL_INGOT.toStack(64));
        barrel.setItem(0, new ItemStack(Items.IRON_INGOT, 64));
        barrel.setItem(1, new ItemStack(Items.IRON_INGOT, 64));
        barrel.setItem(2, new ItemStack(Items.DRIED_KELP, 5));
        barrel.setItem(3, new ItemStack(Items.COAL, 2));
        for (int i = 1; i < chest.getContainerSize(); i++) chest.setItem(i, new ItemStack(Items.STONE, 64));
        chest.setItem(0, Armory.STEEL_INGOT.toStack(63));
        var steel = Armory.STEEL_INGOT.get();
        test.startSequence()
                .thenWaitUntil(() -> test.assertTrue(chest.countItem(steel) == 64, "Only the last free space fits"))
                .thenExecuteAfter(20, () -> {
                    test.assertTrue(arc.progress() == 0 && arc.energyStorage().getAmountAsInt() == 6000
                            && arc.countItem(Items.IRON_INGOT) == 64 && arc.countItem(Items.COAL) == 2
                            && barrel.countItem(Items.IRON_INGOT) == 64 && barrel.countItem(Items.DRIED_KELP) == 5,
                            "Redstone pauses work but the current recipe keeps its second input free for coal");
                    chest.removeItem(0, 64);
                })
                .thenExecuteAfter(39, () -> test.assertTrue(hopper.isEmpty() && chest.countItem(steel) == 0
                        && arc.countItem(steel) == 63, "Two failed pushes delay retry without filling the feed hopper"))
                .thenExecuteAfter(1, () -> {
                    test.assertTrue(chest.countItem(steel) == 63 && arc.countItem(steel) == 0, "Retry at 40 ticks");
                    arc.setItem(arc.kind.output, Armory.STEEL_INGOT.toStack(2));
                })
                .thenExecuteAfter(10, () -> {
                    test.assertTrue(chest.countItem(steel) == 64 && arc.countItem(steel) == 1, "Normal interval resumes");
                    PoweredMachineBlock.setDamaged(test.getLevel(), arc.getBlockPos(), true);
                    barrel.setItem(3, new ItemStack(Items.COAL, 4));
                    chest.removeItem(0, 64);
                })
                .thenExecuteAfter(12, () -> test.assertTrue(arc.countItem(Items.COAL) == 2 && barrel.countItem(Items.COAL) == 4
                        && arc.countItem(steel) == 1 && chest.countItem(steel) == 0, "Damage stops both directions"))
                .thenSucceed();
    }
}
