package dev.beatjapgun.checks;

import dev.beatjapgun.power.PowerCableBlock;
import dev.beatjapgun.power.io.ConveyorBeltBlock;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BarrelBlockEntity;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.transfer.item.ItemResource;
import net.neoforged.neoforge.transfer.transaction.Transaction;

final class ConveyorChecks {
    static void line(GameTestHelper test) {
        var start = new BlockPos(2, 1, 2);
        var battery = PowerGridChecks.placeBattery(test, start.north(2), 100);
        var belt = ConveyorBeltBlock.BLOCK.get().defaultBlockState().setValue(ConveyorBeltBlock.FACING, Direction.EAST);
        for (int i = 0; i < 4; i++) test.setBlock(start.east(i), belt);
        for (int i = 0; i < 2; i++) {
            var tap = start.east(i).north();
            test.setBlock(tap.below(), Blocks.STONE);
            test.setBlock(tap, PowerCableBlock.BLOCK.get());
        }
        var end = start.east(4);
        test.setBlock(end, Blocks.BARREL);
        var barrel = test.getBlockEntity(end, BarrelBlockEntity.class);
        barrel.setItem(0, new ItemStack(Items.SNOWBALL, 15));
        for (int i = 1; i < barrel.getContainerSize(); i++) barrel.setItem(i, new ItemStack(Items.STONE, 64));

        test.runAfterDelay(2, () -> {
            var level = test.getLevel();
            var pos = test.absolutePos(start);
            var facing = test.getAbsoluteDirection(Direction.EAST);
            test.assertTrue(level.getCapability(Capabilities.Item.BLOCK, pos, facing) == null, "No backfeed at the exit");
            var port = level.getCapability(Capabilities.Item.BLOCK, pos, facing.getOpposite());
            var snow = ItemResource.of(Items.SNOWBALL);
            try (var tx = Transaction.openRoot()) {
                port.insert(snow, 32, tx);
            }
            try (var tx = Transaction.openRoot()) {
                test.assertTrue(port.insert(0, snow, 64, tx) == 16 && port.insert(ItemResource.of(Items.APPLE), 3, tx) == 3
                        && port.insert(snow, 1, tx) == 0 && port.extract(snow, 1, tx) == 0,
                        "Rollback restores both packets, stack limits and one-way access");
                tx.commit();
            }
            int before = battery.energyStorage().getAmountAsInt();
            test.runAfterDelay(9, () -> test.assertTrue(barrel.countItem(Items.SNOWBALL) == 15, "No double tick at handoff"));
            test.runAfterDelay(10, () -> test.assertTrue(barrel.countItem(Items.SNOWBALL) == 16
                    && before - battery.energyStorage().getAmountAsInt() == 10, "Four segments in ten ticks, one charge per line"));
            test.runAfterDelay(14, () -> {
                barrel.removeItem(1, 64);
                barrel.removeItem(2, 64);
            });
            test.runAfterDelay(18, () -> {
                test.assertTrue(barrel.getItem(1).is(Items.SNOWBALL) && barrel.getItem(1).getCount() == 15
                        && barrel.getItem(2).is(Items.APPLE) && barrel.getItem(2).getCount() == 3,
                        "A partial insert leaves the remainder ahead of the second packet");
                test.succeed();
            });
        });
    }
}
