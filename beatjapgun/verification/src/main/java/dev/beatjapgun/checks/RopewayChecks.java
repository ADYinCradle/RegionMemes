package dev.beatjapgun.checks;

import dev.beatjapgun.power.ropeway.RopewayBlock;
import dev.beatjapgun.power.ropeway.RopewayLines;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtOps;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BarrelBlockEntity;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

final class RopewayChecks {
    @SuppressWarnings("removal")
    static void link(GameTestHelper test) {
        var level = test.getLevel();
        var first = new BlockPos(1, 1, 2);
        var tower = first.south(32);
        var last = tower.offset(2, 1, 2);
        test.setBlock(first, RopewayBlock.STATION.get());
        test.setBlock(tower, RopewayBlock.TOWER.get());
        test.setBlock(last, RopewayBlock.STATION.get());
        var start = test.absolutePos(first);
        var relay = test.absolutePos(tower);
        var end = test.absolutePos(last);
        var player = test.makeMockServerPlayerInLevel();
        try {
            player.setGameMode(GameType.CREATIVE);
            var rope = new ItemStack(RopewayBlock.ROPE.get(), 3);
            player.setItemInHand(InteractionHand.MAIN_HAND, rope);
            click(player, start, end);
            test.assertTrue(rope.getCount() == 3 && RopewayLines.get(level).at(start) == null,
                    "An overlong shortcut costs nothing");
            click(player, start, relay);
            reload(level);
            click(player, relay, start);
            test.assertTrue(rope.getCount() == 2 && !RopewayLines.get(level).at(relay).complete(),
                    "A 32-block span survives reload and cannot loop back to its departure");
            click(player, relay, end);
            reload(level);
            var lines = RopewayLines.get(level);
            var line = lines.at(start);
            test.assertTrue(rope.getCount() == 1 && line.complete() && line.nodes().equals(List.of(start, relay, end))
                    && lines.at(relay) == line && lines.at(end) == line && line.path().length() == 35,
                    "Two paid spans reload as one directed route with a rebuilt path");

            player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(
                    BuiltInRegistries.ITEM.getValue(Identifier.parse("beatjapgun:wrench"))));
            player.setShiftKeyDown(true);
            click(player, relay, relay);
            test.assertTrue(lines.at(start) == null && lines.at(relay) == null && lines.at(end) == null
                    && level.getBlockState(relay).is(RopewayBlock.TOWER.get()), "Cut frees all nodes and keeps the tower");
            test.assertItemEntityCountIs(RopewayBlock.ROPE.get(), tower, 1, 2);

            player.setShiftKeyDown(false);
            player.setItemInHand(InteractionHand.MAIN_HAND, rope);
            click(player, start, relay);
            level.removeBlock(start, false);
            level.removeBlock(relay, false);
            test.assertItemEntityCountIs(RopewayBlock.ROPE.get(), first, 1, 1);
            test.assertItemEntityCountIs(RopewayBlock.ROPE.get(), tower, 1, 2);
            test.succeed();
        } finally {
            level.getServer().getPlayerList().remove(player);
        }
    }

    static void cargo(GameTestHelper test) {
        var level = test.getLevel();
        var first = new BlockPos(1, 1, 2);
        var tower = first.offset(1, 1, 5);
        var last = first.south(10);
        test.setBlock(first, RopewayBlock.STATION.get(), test.getAbsoluteDirection(Direction.WEST));
        test.setBlock(tower, RopewayBlock.TOWER.get());
        test.setBlock(last, RopewayBlock.STATION.get(), test.getAbsoluteDirection(Direction.SOUTH));
        test.setBlock(first.east(), Blocks.BARREL);
        test.setBlock(last.north(), Blocks.BARREL);
        var source = test.getBlockEntity(first.east(), BarrelBlockEntity.class);
        var target = test.getBlockEntity(last.north(), BarrelBlockEntity.class);
        var a = new ItemStack(Items.COPPER_INGOT, 13);
        a.set(DataComponents.CUSTOM_NAME, Component.literal("A"));
        var b = new ItemStack(Items.COPPER_INGOT, 9);
        b.set(DataComponents.CUSTOM_NAME, Component.literal("B"));
        b.set(DataComponents.MAX_STACK_SIZE, 16);
        source.setItem(0, a.copy());
        source.setItem(1, b.copy());
        source.setItem(2, new ItemStack(Items.COPPER_INGOT, 7));
        target.setItem(0, a.copyWithCount(61));
        for (int i = 1; i < target.getContainerSize(); i++) target.setItem(i, new ItemStack(Items.STONE, 64));

        var rope = new ItemStack(RopewayBlock.ROPE.get(), 3);
        span(test, rope, first, tower);
        test.runAfterDelay(1, () -> {
            test.assertTrue(source.countItem(Items.COPPER_INGOT) == 29, "No pickup on a line ending at a tower");
            span(test, rope, tower, last);
        });
        test.runAfterDelay(2, () -> {
            test.assertTrue(source.countItem(Items.COPPER_INGOT) == 16, "The first active tick launches one stack");
        });
        test.runAfterDelay(22, () -> {
            test.assertTrue(source.countItem(Items.COPPER_INGOT) == 7, "A second bucket launches after 20 ticks");
        });
        // Each span is sqrt(27) blocks. The first delivery is 35 ticks after dispatch.
        test.runAfterDelay(37, () -> {
            var saved = save(level);
            test.assertTrue(ItemStack.matches(target.getItem(0), a.copyWithCount(64)), "Only three fit on arrival");
            reload(level, saved);
            test.assertValueEqual(save(level), saved, "Cargo, progress and cooldown survive NBT");
            target.removeItem(0, 4);
        });
        test.runAfterDelay(38, () -> {
            level.removeBlock(test.absolutePos(tower), false);
            level.removeBlock(test.absolutePos(first), false);
            var drops = test.getEntities(EntityTypes.ITEM, tower, 1);
            test.assertTrue(RopewayLines.get(level).at(test.absolutePos(last)) == null
                    && ItemStack.matches(target.getItem(0), a.copyWithCount(64)) && source.countItem(Items.COPPER_INGOT) == 7
                    && drops.stream().anyMatch(drop -> ItemStack.matches(drop.getItem(), a.copyWithCount(6)))
                    && drops.stream().anyMatch(drop -> ItemStack.matches(drop.getItem(), b)),
                    "After four more transfers, removing the tower returns six A and nine B with their components");
            test.assertItemEntityCountIs(Items.COPPER_INGOT, tower, 1, 15);
            test.assertItemEntityCountIs(RopewayBlock.ROPE.get(), tower, 1, 2);
            test.assertTrue(test.getEntities(EntityTypes.ITEM, first, 1).isEmpty(), "No second refund at departure");
            test.succeed();
        });
    }

    @SuppressWarnings("removal")
    private static void span(GameTestHelper test, ItemStack rope, BlockPos from, BlockPos to) {
        var player = test.makeMockServerPlayerInLevel();
        try {
            player.setGameMode(GameType.CREATIVE);
            player.setItemInHand(InteractionHand.MAIN_HAND, rope);
            click(player, test.absolutePos(from), test.absolutePos(to));
        } finally {
            test.getLevel().getServer().getPlayerList().remove(player);
        }
    }

    private static void click(ServerPlayer player, BlockPos... positions) {
        for (var pos : positions) {
            player.snapTo(Vec3.atBottomCenterOf(pos.west()));
            var hit = new BlockHitResult(Vec3.atCenterOf(pos).add(-.5, 0, 6.0 / 16), Direction.WEST, pos, false);
            player.gameMode.useItemOn(player, player.level(), player.getMainHandItem(), InteractionHand.MAIN_HAND, hit);
        }
    }

    private static CompoundTag save(ServerLevel level) {
        var ops = level.registryAccess().createSerializationContext(NbtOps.INSTANCE);
        return (CompoundTag) RopewayLines.TYPE.codec().encodeStart(ops, RopewayLines.get(level)).getOrThrow();
    }

    private static void reload(ServerLevel level) { reload(level, save(level)); }

    private static void reload(ServerLevel level, CompoundTag data) {
        var type = RopewayLines.TYPE;
        var ops = level.registryAccess().createSerializationContext(NbtOps.INSTANCE);
        level.getDataStorage().set(type, type.codec().parse(ops, data).getOrThrow());
    }
}
