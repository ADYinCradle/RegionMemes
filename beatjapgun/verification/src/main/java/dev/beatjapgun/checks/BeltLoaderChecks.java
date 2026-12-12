package dev.beatjapgun.checks;

import dev.beatjapgun.power.io.BeltLoaderBlock;
import dev.beatjapgun.power.io.BeltLoaderBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BarrelBlockEntity;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.storage.TagValueInput;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.transfer.ResourceHandlerUtil;
import net.neoforged.neoforge.transfer.item.ItemResource;
import net.neoforged.neoforge.transfer.transaction.Transaction;

final class BeltLoaderChecks {
    static void transfer(GameTestHelper test) {
        var site = new BlockPos(3, 2, 2);
        var level = test.getLevel();
        test.setBlock(site, BeltLoaderBlock.BLOCK.get().defaultBlockState().setValue(BeltLoaderBlock.FACING, Direction.UP));
        test.setBlock(site.below(), Blocks.CHEST);
        test.setBlock(site.above(), Blocks.BARREL);
        var loader = test.getBlockEntity(site, BeltLoaderBlockEntity.class);
        var chest = test.getBlockEntity(site.below(), ChestBlockEntity.class);
        var barrel = test.getBlockEntity(site.above(), BarrelBlockEntity.class);
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.IRON_INGOT));
        test.useBlock(site, player);
        var pos = loader.getBlockPos();
        var input = level.getCapability(Capabilities.Item.BLOCK, pos, Direction.DOWN);
        var source = level.getCapability(Capabilities.Item.BLOCK, pos.below(), Direction.UP);
        var cargo = new ItemStack(Items.IRON_INGOT, 13);
        cargo.set(DataComponents.CUSTOM_NAME, Component.literal("Batch 1"));
        chest.setItem(0, new ItemStack(Items.COPPER_INGOT, 4));
        chest.setItem(1, cargo.copy());
        var iron = ItemResource.of(cargo);
        try (var tx = Transaction.openRoot()) {
            test.assertTrue(player.getMainHandItem().isEmpty() && input.getResource(0).isEmpty()
                    && input.extract(ItemResource.of(Items.IRON_INGOT), 1, tx) == 0
                    && input.insert(ItemResource.of(Items.COPPER_INGOT), 1, tx) == 0
                    && level.getCapability(Capabilities.Item.BLOCK, pos, Direction.UP) == null
                    && level.getCapability(Capabilities.Item.BLOCK, pos, null) == null, "Only a filtered rear inlet is exposed");
            test.assertTrue(input.insert(iron, 13, tx) == 13 && input.insert(iron, 1, tx) == 0,
                    "Only one delivery fits in the same transaction");
        }
        test.assertTrue(barrel.isEmpty(), "Simulation leaves no cargo behind");
        barrel.setItem(0, cargo.copyWithCount(61));
        for (int i = 1; i < barrel.getContainerSize(); i++) barrel.setItem(i, new ItemStack(Items.STONE, 64));
        int moved = ResourceHandlerUtil.move(source, input, iron::equals, 13, null);
        test.assertTrue(moved == 3 && barrel.countItem(Items.IRON_INGOT) == 64 && chest.countItem(Items.IRON_INGOT) == 10,
                "Rollback releases the interval and only the accepted part leaves the chest");
        barrel.removeItem(1, 64);
        var saved = loader.saveWithoutMetadata(level.registryAccess());
        loader.loadWithComponents(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), new CompoundTag()));
        test.assertTrue(loader.sample().isEmpty(), "Missing sample data allows all items");
        loader.loadWithComponents(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), saved));

        test.startSequence()
                .thenExecuteAfter(9, () -> {
                    test.assertTrue(barrel.getItem(1).isEmpty(), "Push and pull share the saved cooldown");
                    test.setBlock(site.east(), Blocks.REDSTONE_BLOCK);
                })
                .thenExecuteAfter(11, () -> {
                    try (var tx = Transaction.openRoot()) {
                        test.assertTrue(barrel.getItem(1).isEmpty() && input.insert(iron, 1, tx) == 0,
                                "Redstone stops both paths");
                    }
                    test.setBlock(site.east(), Blocks.AIR);
                })
                .thenWaitUntil(() -> test.assertTrue(barrel.getItem(1).getCount() == 10, "Pull resumes"))
                .thenExecute(() -> {
                    test.assertTrue(ItemStack.isSameItemSameComponents(barrel.getItem(1), cargo)
                            && chest.countItem(Items.COPPER_INGOT) == 4 && chest.countItem(Items.IRON_INGOT) == 0,
                            "ID filter skips copper and preserves the named cargo");
                    level.destroyBlock(pos, true);
                    test.assertItemEntityCountIs(Items.IRON_INGOT, site, 1, 1);
                    test.assertItemEntityCountIs(BeltLoaderBlock.BLOCK.get().asItem(), site, 1, 1);
                })
                .thenSucceed();
    }
}
