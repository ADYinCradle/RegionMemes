package dev.beatjapgun.checks;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.power.BatteryBoxBlock;
import dev.beatjapgun.power.BatteryBoxBlockEntity;
import dev.beatjapgun.power.IndustryMetrics;
import dev.beatjapgun.power.PowerCableBlock;
import dev.beatjapgun.power.PoweredMachineBlock;
import dev.beatjapgun.power.generator.AmbientGeneratorBlockEntity;
import dev.beatjapgun.power.generator.FuelGeneratorBlockEntity;
import dev.beatjapgun.power.generator.GeneratorBlock;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.SectionPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.HopperBlock;
import net.minecraft.world.level.block.LiquidBlock;
import net.minecraft.world.level.block.entity.HopperBlockEntity;
import net.minecraft.world.level.storage.TagValueInput;
import net.neoforged.neoforge.transfer.transaction.Transaction;

final class GeneratorChecks {
    static void fuel(GameTestHelper test) {
        var level = test.getLevel();
        var pos = new BlockPos(2, 2, 2);
        test.setBlock(pos, GeneratorBlock.DIESEL.get());
        test.setBlock(pos.east().below(), Blocks.STONE);
        test.setBlock(pos.east(), PowerCableBlock.BLOCK.get());
        test.setBlock(pos.east(2), BatteryBoxBlock.BLOCK.get());
        test.setBlock(pos.west(), Blocks.HOPPER.defaultBlockState().setValue(HopperBlock.FACING, Direction.EAST));
        var diesel = test.getBlockEntity(pos, FuelGeneratorBlockEntity.class);
        var battery = test.getBlockEntity(pos.east(2), BatteryBoxBlockEntity.class);
        var full = BuiltInRegistries.ITEM.getValue(Armory.id("diesel_bucket"));
        test.getBlockEntity(pos.west(), HopperBlockEntity.class).setItem(0, new ItemStack(full));
        var buckets = new ItemStack(Items.BUCKET);
        buckets.setCount(buckets.getMaxStackSize());
        diesel.setItem(1, buckets);

        var boiler = pos.east(7);
        test.setBlock(boiler, GeneratorBlock.STEAM.get());
        var steam = test.getBlockEntity(boiler, FuelGeneratorBlockEntity.class);
        var tag = new CompoundTag();
        tag.putInt("energy", 7990);
        steam.loadWithComponents(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), tag));
        steam.setItem(0, new ItemStack(Items.COAL));
        test.setBlock(boiler.east(4), GeneratorBlock.CHARCOAL.get());
        var gas = test.getBlockEntity(boiler.east(4), FuelGeneratorBlockEntity.class);
        test.assertTrue(steam.canPlaceItemThroughFace(0, new ItemStack(Items.CHARCOAL), Direction.UP)
                && !gas.canPlaceItem(0, new ItemStack(Items.COAL)), "Only steam accepts both vanilla coals");
        gas.setItem(0, new ItemStack(Items.CHARCOAL));

        test.runAfterDelay(2, () -> {
            test.assertTrue(diesel.getItem(0).is(full) && battery.energyStorage().getAmountAsInt() == 0,
                    "The side hopper inserts diesel but a full bucket slot prevents ignition");
            diesel.removeItem(1, buckets.getCount());
            test.setBlock(pos.below(), Blocks.HOPPER);
            test.assertTrue(steam.getItem(0).is(Items.COAL) && steam.fuelTicks() == 0, "A dry boiler keeps its coal");
            var player = test.makeMockPlayer(GameType.SURVIVAL);
            player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.WATER_BUCKET));
            test.useBlock(boiler, player);
            test.assertTrue(player.getMainHandItem().is(Items.BUCKET) && steam.water() == 1000,
                    "Pouring a water bucket returns the empty bucket");
        });
        test.runAfterDelay(3, () -> {
            var generating = IndustryMetrics.snapshot(level);
            PoweredMachineBlock.setDamaged(level, steam.getBlockPos(), true);
            var stopped = IndustryMetrics.snapshot(level);
            test.assertTrue(generating.generationFePerTick() - stopped.generationFePerTick() == 10,
                    "The snapshot counts the 10 FE that fit, then excludes the damaged generator");
            PoweredMachineBlock.setDamaged(level, steam.getBlockPos(), false);
        });
        test.runAfterDelay(5, () -> {
            test.assertTrue(battery.energyStorage().getAmountAsInt() == 360 && diesel.fuelTicks() == 1197
                    && test.getBlockState(pos).getAnalogOutputSignal(level, test.absolutePos(pos), Direction.NORTH) == 15,
                    "Three ticks of diesel reach the battery at 120 FE/t and the comparator reads fuel");
            test.setBlock(pos.north(), Blocks.REDSTONE_BLOCK);
            var saved = steam.saveWithoutMetadata(level.registryAccess());
            steam.loadWithComponents(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), saved));
            test.assertTrue(steam.energyStorage().getAmountAsInt() == 8000 && steam.water() == 900 && steam.fuelTicks() == 1600,
                    "A reload preserves water and the unused fuel fraction after just 10 FE fit");
            test.setBlock(boiler.north(), Blocks.WATER);
        });
        test.runAfterDelay(9, () -> {
            test.assertTrue(!test.getBlockState(pos).getValue(PoweredMachineBlock.ACTIVE) && diesel.fuelTicks() == 1197
                    && battery.energyStorage().getAmountAsInt() == 360, "Redstone freezes combustion and output");
            test.setBlock(pos.north(), Blocks.AIR);
            try (var tx = Transaction.openRoot()) {
                steam.energyStorage().extract(40, tx);
                tx.commit();
            }
        });
        test.runAfterDelay(24, () -> {
            test.assertTrue(battery.energyStorage().getAmountAsInt() == 2160
                    && test.getBlockEntity(pos.below(), HopperBlockEntity.class).countItem(Items.BUCKET) == 1,
                    "Diesel resumes and the bottom hopper receives exactly one empty bucket");
            test.assertTrue(steam.fuelTicks() == 1599 && steam.water() == FuelGeneratorBlockEntity.TANK,
                    "The boiler replaces 40 FE, stops when full and refills from an adjacent water source");
            test.assertTrue(gas.energyStorage().getAmountAsInt() == 24 * 45 && gas.fuelTicks() == 1400 - 24,
                    "Charcoal provides 70 seconds at 45 FE/t");
            test.succeed();
        });
    }

    static void ambient(GameTestHelper test) {
        var start = new BlockPos(1, 1, 3);
        var first = SectionPos.sectionRelative(test.absolutePos(start).getX()) <= 11 ? start : start.east(4);
        for (int i = 0; i < 5; i++) test.setBlock(first.east(i), GeneratorBlock.WATER_WHEEL.get());
        var water = first.north();
        var flow = Blocks.WATER.defaultBlockState().setValue(LiquidBlock.LEVEL, 1);
        test.setBlock(water.west(), Blocks.WATER);
        test.setBlock(water, flow);
        for (int x = 2; x <= 5; x++) for (int y = -1; y <= 1; y++) test.setBlock(water.east(x).above(y), flow);

        var wind = new BlockPos(12, 1, 2);
        test.setBlock(wind, GeneratorBlock.WIND.get());
        test.setBlock(wind.east(5), GeneratorBlock.WIND.get());
        test.runAfterDelay(2, () -> {
            test.assertTrue(rate(test, first) == 15 && rate(test, first.east(3)) == 30 && rate(test, first.east(4)) == 0,
                    "Only flowing water counts, one to nine cells yield 15 to 30 FE/t, and a fifth wheel stays idle");
            test.assertTrue(rate(test, wind) >= 10 && rate(test, wind.east(5)) >= 10, "Five blocks of separation permit wind power");
            test.setBlock(wind.east(5), Blocks.AIR);
            test.setBlock(wind.east(4), GeneratorBlock.WIND.get());
        });
        test.runAfterDelay(23, () -> {
            test.assertTrue(rate(test, wind) == 0 && rate(test, wind.east(4)) == 0,
                    "The next sample stops both turbines at a four-block separation");
            test.succeed();
        });
    }

    private static int rate(GameTestHelper test, BlockPos pos) {
        return test.getBlockEntity(pos, AmbientGeneratorBlockEntity.class).rate();
    }
}
