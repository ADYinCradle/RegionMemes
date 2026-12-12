package dev.beatjapgun.checks;

import dev.beatjapgun.power.PowerCableBlock;
import dev.beatjapgun.power.io.ConveyorBeltBlock;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BarrelBlockEntity;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.transfer.item.ItemResource;
import net.neoforged.neoforge.transfer.transaction.Transaction;

final class ConveyorChecks {
    static void sorting(GameTestHelper test) {
        var site = new BlockPos(3, 1, 2);
        test.setBlock(site, ConveyorBeltBlock.SORTING.get());
        test.setBlock(site.west(), Blocks.BARREL);
        test.setBlock(site.north(), Blocks.BARREL);
        test.setBlock(site.east(), Blocks.BARREL);
        var left = test.getBlockEntity(site.west(), BarrelBlockEntity.class);
        var front = test.getBlockEntity(site.north(), BarrelBlockEntity.class);
        var right = test.getBlockEntity(site.east(), BarrelBlockEntity.class);
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.IRON_INGOT));
        test.useBlock(site, player);
        var named = new ItemStack(Items.IRON_INGOT);
        named.set(DataComponents.CUSTOM_NAME, Component.literal("Batch 1"));
        var copper = ItemResource.of(Items.COPPER_INGOT);
        var inlet = test.getLevel().getCapability(Capabilities.Item.BLOCK, test.absolutePos(site),
                test.getAbsoluteDirection(Direction.SOUTH));
        try (var tx = Transaction.openRoot()) {
            inlet.insert(copper, 12, tx);
        }
        try (var tx = Transaction.openRoot()) {
            inlet.insert(ItemResource.of(named), 7, tx);
            inlet.insert(copper, 4, tx);
            tx.commit();
        }
        test.startSequence()
                .thenExecuteAfter(10, () -> {
                    test.assertTrue(ItemStack.isSameItemSameComponents(named, left.getItem(0))
                            && left.countItem(Items.IRON_INGOT) == 7 && front.countItem(Items.COPPER_INGOT) == 4,
                            "Rollback frees both slots and the ID filter preserves cargo components");
                    test.useBlock(site, player);
                    test.assertTrue(player.getMainHandItem().is(Items.IRON_INGOT), "Sample returned");
                    player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(BuiltInRegistries.ITEM.getValue(
                            Identifier.fromNamespaceAndPath("beatjapgun", "wrench"))));
                    test.useBlock(site, player);
                    right.setItem(0, new ItemStack(Items.APPLE, 62));
                    for (int i = 1; i < right.getContainerSize(); i++) right.setItem(i, new ItemStack(Items.STONE, 64));
                    try (var tx = Transaction.openRoot()) {
                        inlet.insert(ItemResource.of(Items.APPLE), 7, tx);
                        inlet.insert(copper, 3, tx);
                        tx.commit();
                    }
                })
                .thenExecuteAfter(8, () -> {
                    test.assertTrue(right.countItem(Items.APPLE) == 64 && inlet.getAmountAsLong(0) == 5
                            && inlet.getAmountAsLong(1) == 3, "A partial receipt holds the turn and the queue");
                    right.removeItem(1, 64);
                })
                .thenExecuteAfter(6, () -> test.assertTrue(right.countItem(Items.APPLE) == 69
                        && left.countItem(Items.COPPER_INGOT) == 3, "Only the next whole parcel switches sides"))
                .thenSucceed();
    }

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
