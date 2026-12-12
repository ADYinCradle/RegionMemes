package dev.beatjapgun.checks;

import dev.beatjapgun.power.ropeway.RopewayBlock;
import dev.beatjapgun.power.ropeway.RopewayLines;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.NbtOps;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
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

    private static void click(ServerPlayer player, BlockPos... positions) {
        for (var pos : positions) {
            player.snapTo(Vec3.atBottomCenterOf(pos.west()));
            var hit = new BlockHitResult(Vec3.atCenterOf(pos).add(-.5, 0, 6.0 / 16), Direction.WEST, pos, false);
            player.gameMode.useItemOn(player, player.level(), player.getMainHandItem(), InteractionHand.MAIN_HAND, hit);
        }
    }

    private static void reload(ServerLevel level) {
        var type = RopewayLines.TYPE;
        var data = type.codec().encodeStart(NbtOps.INSTANCE, RopewayLines.get(level)).getOrThrow();
        level.getDataStorage().set(type, type.codec().parse(NbtOps.INSTANCE, data).getOrThrow());
    }
}
