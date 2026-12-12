package dev.beatjapgun.checks;

import dev.beatjapgun.power.ropeway.RopewayBlock;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.item.MissingItemModel;
import net.minecraft.commands.arguments.EntityAnchorArgument.Anchor;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

final class RopewayClientChecks {
    private record View(String name, BlockPos pos, int fov, int ropes) {}
    private static List<View> views;
    private static int index, ticks, previousFov;
    private static ItemStack previousHand;

    static void arrange(Minecraft client) {
        var models = client.getModelManager();
        var blocks = models.getBlockStateModelSet();
        for (var id : List.of(RopewayBlock.STATION.getId(), RopewayBlock.TOWER.getId(), RopewayBlock.ROPE.getId()))
            if (models.getItemModel(id) instanceof MissingItemModel) throw new AssertionError("Missing " + id);
        for (var block : List.of(RopewayBlock.STATION.get(), RopewayBlock.TOWER.get())) {
            for (var facing : Direction.Plane.HORIZONTAL) {
                var state = block.defaultBlockState().setValue(RopewayBlock.FACING, facing);
                if (blocks.get(state) == blocks.missingModel()) throw new AssertionError("Missing model for " + state);
            }
        }
        if (!Component.translatable("ropeway.beatjapgun.complete", 2).getString().contains("终站"))
            throw new AssertionError("Missing Chinese ropeway feedback");

        var tower = client.player.blockPosition().west(3);
        var first = tower.east().north(3);
        var last = tower.east().south(3);
        views = List.of(new View("start", first, 42, 4), new View("tower", tower, 44, 3),
                new View("resume", tower, 92, 3), new View("complete", last, 42, 2));
        previousFov = client.options.fov().get();
        var server = client.getSingleplayerServer();
        var id = client.player.getUUID();
        server.execute(() -> {
            var player = server.getPlayerList().getPlayer(id);
            var level = player.level();
            var station = RopewayBlock.STATION.get().defaultBlockState().setValue(RopewayBlock.FACING, Direction.SOUTH);
            for (var pos : List.of(first, tower, last)) {
                level.setBlockAndUpdate(pos.below(), Blocks.SPRUCE_PLANKS.defaultBlockState());
                level.setBlockAndUpdate(pos, pos.equals(tower) ? RopewayBlock.TOWER.get().defaultBlockState()
                        .setValue(RopewayBlock.FACING, Direction.WEST) : station);
            }
            previousHand = player.getMainHandItem();
            player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(RopewayBlock.ROPE.get(), 4));
        });
    }

    static boolean ready(Minecraft client) {
        var view = views.get(index);
        var player = client.player;
        if (!player.getMainHandItem().is(RopewayBlock.ROPE.get())
                || !(client.level.getBlockState(view.pos()).getBlock() instanceof RopewayBlock)) return false;
        if (++ticks == 1) {
            client.options.fov().set(view.fov());
            var target = Vec3.atCenterOf(view.pos());
            if (client.level.getBlockState(view.pos()).is(RopewayBlock.TOWER.get())) target = target.add(6.0 / 16, 0, 7.0 / 16);
            player.lookAt(Anchor.EYES, target);
        }
        if (ticks == 5) {
            if (!(player.pick(player.blockInteractionRange(), 1, false) instanceof BlockHitResult hit)
                    || !hit.getBlockPos().equals(view.pos())) throw new AssertionError("Missed " + view.name());
            client.gameMode.useItemOn(player, InteractionHand.MAIN_HAND, hit);
        }
        return ticks >= 16 && player.getMainHandItem().getCount() == view.ropes();
    }

    static String pictureName() { return "ropeway-" + views.get(index).name() + ".png"; }

    static boolean advance(Minecraft client) {
        ticks = 0;
        if (++index < views.size()) return true;
        client.options.fov().set(previousFov);
        var server = client.getSingleplayerServer();
        var id = client.player.getUUID();
        server.execute(() -> {
            var player = server.getPlayerList().getPlayer(id);
            player.setItemInHand(InteractionHand.MAIN_HAND, previousHand);
            for (var pos : views.stream().map(View::pos).distinct().toList()) player.level().removeBlock(pos, false);
        });
        return false;
    }
}
