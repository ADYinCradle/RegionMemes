package dev.beatjapgun.checks;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.emplaced.EmplacementBlockEntity;
import dev.beatjapgun.emplaced.EmplacementItem;
import dev.beatjapgun.emplaced.client.EmplacementClient;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.item.MissingItemModel;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.locale.Language;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

final class EmplacementClientChecks {
    private static BlockPos center;

    static void arrange(Minecraft client) {
        var models = client.getModelManager();
        var states = models.getBlockStateModelSet();
        for (var name : List.of("maxim_type24", "type92_hmg", "mortar_82")) {
            var id = Armory.id(name);
            if (models.getItemModel(id) instanceof MissingItemModel) throw new AssertionError("Missing " + id);
            var block = BuiltInRegistries.BLOCK.getValue(id);
            for (var state : block.getStateDefinition().getPossibleStates())
                if (states.get(state) == states.missingModel()) throw new AssertionError("Missing " + state);
        }
        for (var key : List.of("place", "blocked", "deploying", "enter", "occupied", "leave", "no_room"))
            if (!Language.getInstance().has("emplaced.beatjapgun." + key)) throw new AssertionError("Missing prompt " + key);

        var server = client.getSingleplayerServer();
        var id = client.player.getUUID();
        center = client.player.blockPosition().north(3);
        client.player.setYRot(180);
        client.player.setXRot(28);
        server.execute(() -> {
            var player = server.getPlayerList().getPlayer(id);
            var level = player.level();
            for (var pos : List.of(center, center.east(2), center.west(2)))
                level.setBlockAndUpdate(pos.below(), Blocks.STONE.defaultBlockState());
            level.setBlockAndUpdate(center.west(2), BuiltInRegistries.BLOCK.getValue(Armory.id("type92_hmg")).defaultBlockState());
            level.setBlockAndUpdate(center.east(2), BuiltInRegistries.BLOCK.getValue(Armory.id("mortar_82")).defaultBlockState());
            player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(BuiltInRegistries.ITEM.getValue(Armory.id("maxim_type24"))));
        });
    }

    static boolean previewReady(Minecraft client) {
        var stack = client.player.getMainHandItem();
        if (!(stack.getItem() instanceof EmplacementItem item)
                || !(client.hitResult instanceof BlockHitResult hit) || !hit.getBlockPos().equals(center.below())
                || !(client.level.getBlockEntity(center.east(2)) instanceof EmplacementBlockEntity)) return false;
        var open = EmplacementClient.preview(client, item, new BlockPlaceContext(client.player, InteractionHand.MAIN_HAND, stack, hit));
        var occupied = center.east(2);
        var blocked = new BlockHitResult(Vec3.atBottomCenterOf(occupied), Direction.UP, occupied.below(), false);
        if (!open.allowed() || !open.pos().equals(center) || open.parts().isEmpty()
                || EmplacementClient.preview(client, item, new BlockPlaceContext(client.player, InteractionHand.MAIN_HAND, stack, blocked)).allowed())
            throw new AssertionError("Expected a green preview on open ground and red in an occupied cell");
        return true;
    }

    static boolean placed(Minecraft client) {
        client.player.setXRot(18);
        if (!(client.level.getBlockEntity(center) instanceof EmplacementBlockEntity station)
                || !station.ready() || !client.player.getMainHandItem().isEmpty()) return false;
        var prompt = EmplacementClient.prompt(client, station).getString();
        if (!prompt.contains(client.options.keyShift.getTranslatedKeyMessage().getString())
                || !prompt.contains(client.options.keyUse.getTranslatedKeyMessage().getString()))
            throw new AssertionError("Missing bindings in seat prompt " + prompt);
        return true;
    }

    static void clear(Minecraft client) {
        var server = client.getSingleplayerServer();
        server.execute(() -> {
            for (var pos : List.of(center, center.east(2), center.west(2))) server.overworld().removeBlock(pos, false);
        });
    }
}
