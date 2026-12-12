package dev.beatjapgun.checks;

import dev.beatjapgun.armor.PlateTier;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.power.BatteryBoxBlock;
import dev.beatjapgun.power.BatteryBoxBlockEntity;
import dev.beatjapgun.power.PoweredMachineBlock;
import dev.beatjapgun.power.PoweredMachineBlockEntity;
import dev.beatjapgun.power.processor.ProcessorBlock;
import dev.beatjapgun.power.processor.ProcessorBlockEntity;
import dev.beatjapgun.power.processor.ProcessorMenu;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.HopperBlock;
import net.minecraft.world.level.block.entity.HopperBlockEntity;
import net.minecraft.world.level.storage.TagValueInput;

final class ProcessorChecks {
    static void charge(PoweredMachineBlockEntity machine, int energy) {
        var tag = new CompoundTag();
        tag.putInt("energy", energy);
        machine.loadWithComponents(TagValueInput.create(ProblemReporter.DISCARDING, machine.getLevel().registryAccess(), tag));
    }

    static void power(GameTestHelper test) {
        var pos = new BlockPos(2, 2, 2);
        var level = test.getLevel();
        test.setBlock(pos, ProcessorBlock.ARC_FURNACE.get());
        test.setBlock(pos.east(), BatteryBoxBlock.BLOCK.get());
        var furnace = test.getBlockEntity(pos, ProcessorBlockEntity.class);
        var battery = test.getBlockEntity(pos.east(), BatteryBoxBlockEntity.class);
        charge(battery, 1200);
        furnace.setItem(0, new ItemStack(Items.CHARCOAL));
        furnace.setItem(1, new ItemStack(Items.IRON_INGOT));
        test.runAfterDelay(24, () -> {
            var state = test.getBlockState(pos);
            test.assertTrue(furnace.progress() == 20 && !furnace.canWork() && !state.getValue(PoweredMachineBlock.ACTIVE)
                    && state.getAnalogOutputSignal(level, furnace.getBlockPos(), Direction.NORTH) == 3,
                    "An exhausted battery leaves twenty paid ticks and a partial comparator signal");
            furnace.setItem(2, Armory.STEEL_INGOT.toStack(63));
            charge(battery, 4800);
        });
        test.runAfterDelay(28, () -> {
            var saved = furnace.saveWithoutMetadata(level.registryAccess());
            saved.putString("CustomName", "Arc");
            furnace.loadWithComponents(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), saved));
            test.assertTrue(!furnace.canWork() && furnace.progress() == 20 && furnace.energyStorage().getAmountAsInt() == 240
                    && furnace.getName().getString().equals("Arc") && furnace.getItem(1).is(Items.IRON_INGOT),
                    "One free output space blocks a pair of ingots and the save preserves the pending batch");
            furnace.removeItem(2, 1);
            test.assertTrue(furnace.canWork(), "Two free spaces allow work");
            test.setBlock(pos.north(), Blocks.REDSTONE_BLOCK);
        });
        test.runAfterDelay(31, () -> {
            test.assertTrue(!furnace.canWork() && furnace.progress() == 20, "Redstone suspends processing");
            PoweredMachineBlock.setDamaged(level, furnace.getBlockPos(), true);
            test.setBlock(pos.north(), Blocks.AIR);
        });
        test.runAfterDelay(35, () -> {
            test.assertTrue(!furnace.canWork() && furnace.progress() == 20 && furnace.energyStorage().getAmountAsInt() == 420,
                    "Damage suspends both processing and charging");
            PoweredMachineBlock.setDamaged(level, furnace.getBlockPos(), false);
        });
        test.runAfterDelay(115, () -> {
            test.assertTrue(furnace.getItem(0).isEmpty() && furnace.getItem(1).isEmpty()
                    && furnace.countItem(Armory.STEEL_INGOT.get()) == 64 && furnace.energyStorage().getAmountAsInt() == 0,
                    "After repair exactly 6000 FE turn one iron and one charcoal into two steel");
            test.succeed();
        });
    }

    static void batches(GameTestHelper test) {
        var pos = new BlockPos(2, 2, 2);
        var oil = pos.east(5);
        var parts = pos.east(10);
        test.setBlock(pos, ProcessorBlock.PLATE_PRESS.get());
        test.setBlock(oil, ProcessorBlock.OIL_REFINERY.get());
        test.setBlock(parts, ProcessorBlock.VEHICLE_PART_PRESS.get());
        var press = test.getBlockEntity(pos, ProcessorBlockEntity.class);
        var refinery = test.getBlockEntity(oil, ProcessorBlockEntity.class);
        var heavy = test.getBlockEntity(parts, ProcessorBlockEntity.class);
        charge(press, 14400);
        charge(refinery, 4800);
        charge(heavy, 14400);
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        var menu = (ProcessorMenu) press.createMenu(1, player.getInventory(), player);
        player.getInventory().setItem(0, new ItemStack(PlateTier.DIAMOND.plate()));
        menu.quickMoveStack(player, press.kind.output + 1 + 27);
        press.setItem(2, new ItemStack(Items.NETHERITE_INGOT));
        heavy.setItem(0, Armory.STEEL_INGOT.toStack(4));

        refinery.setItem(0, new ItemStack(Items.COAL, 5));
        test.setBlock(oil.above(), Blocks.HOPPER);
        test.setBlock(oil.west(), Blocks.HOPPER.defaultBlockState().setValue(HopperBlock.FACING, Direction.EAST));
        test.getBlockEntity(oil.above(), HopperBlockEntity.class).setItem(0, new ItemStack(Items.COAL));
        test.getBlockEntity(oil.west(), HopperBlockEntity.class).setItem(0, new ItemStack(Items.WATER_BUCKET));

        test.runAfterDelay(20, () -> heavy.setItem(1, new ItemStack(BuiltInRegistries.ITEM.getValue(Armory.id("rubber")), 2)));
        test.runAfterDelay(120, () -> {
            test.assertTrue(heavy.progress() == 100, "Changing from steel sheet to track link resets progress");
            var plate = menu.quickMoveStack(player, press.kind.output);
            test.assertTrue(plate.is(PlateTier.NETHERITE.plate()) && press.isEmpty() && menu.energy() == 7200,
                    "The press consumes the lower plate and ingot and allows shift-taking the upgraded plate");
            press.setItem(0, new ItemStack(PlateTier.NETHERITE.broken()));
        });
        test.runAfterDelay(125, () -> {
            test.assertTrue(!press.canWork() && menu.energy() == 7200, "One broken lining cannot round up to an ingot");
            press.setItem(1, new ItemStack(PlateTier.NETHERITE.broken()));
        });
        test.runAfterDelay(165, () -> {
            test.assertTrue(refinery.getItem(3).is(BuiltInRegistries.ITEM.getValue(Armory.id("diesel_bucket")))
                    && test.getBlockState(oil).getAnalogOutputSignal(test.getLevel(), refinery.getBlockPos(), Direction.NORTH) == 15,
                    "Top feed and side water yield one full bucket and maximum oil signal");
            test.setBlock(oil.below(), Blocks.HOPPER);
        });
        test.runAfterDelay(245, () -> {
            var bottom = test.getBlockEntity(oil.below(), HopperBlockEntity.class);
            test.assertTrue(bottom.countItem(BuiltInRegistries.ITEM.getValue(Armory.id("diesel_bucket"))) == 1
                    && refinery.isEmpty() && bottom.countItem(Items.BUCKET) == 0, "The same bucket exits as diesel");
            test.assertTrue(heavy.getItem(3).is(BuiltInRegistries.ITEM.getValue(Armory.id("track_link")))
                    && heavy.energyStorage().getAmountAsInt() == 0, "Four steel with rubber makes a track link before a tire");
            test.assertTrue(press.getItem(4).is(Items.NETHERITE_INGOT) && press.getItem(4).getCount() == 1
                    && press.getItem(0).isEmpty() && press.getItem(1).isEmpty(), "Two broken linings return one ingot");
            test.succeed();
        });
    }
}
