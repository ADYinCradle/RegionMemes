package dev.regionmemes.checks;

import dev.beatjap.content.AmmoCrateBlockEntity;
import dev.beatjap.content.BeatjapContent;
import io.netty.channel.embedded.EmbeddedChannel;
import java.util.function.Consumer;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.Connection;
import net.minecraft.network.protocol.PacketFlow;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.CommonListenerCookie;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.level.BlockEvent;

final class SitePlanCheck {
    private SitePlanCheck() {}

    static void run(GameTestHelper test) {
        var level = test.getLevel();
        var center = test.absolutePos(new BlockPos(5, 1, 5));
        for (var pos : BlockPos.betweenClosed(center.offset(-4, -1, -4), center.offset(4, -1, 4))) {
            level.setBlockAndUpdate(pos, Blocks.STONE.defaultBlockState());
        }
        var player = (ServerPlayer) test.makeMockServerPlayer(GameType.SURVIVAL);
        var connection = new Connection(PacketFlow.SERVERBOUND);
        var channel = new EmbeddedChannel(connection);
        try {
            new ServerGamePacketListenerImpl(level.getServer(), connection, player,
                    CommonListenerCookie.createInitial(player.getGameProfile(), false)).markClientLoaded();
            player.snapTo(center.west(4), Direction.EAST.toYRot(), 22);
            var paper = item("blueprint_artillery_position");
            player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(paper));
            var inventory = player.getInventory();
            var sandbag = item("sandbag");
            inventory.setItem(1, new ItemStack(sandbag, 8));
            inventory.setItem(9, new ItemStack(sandbag, 10));
            inventory.setItem(10, new ItemStack(item("sandbag_slab"), 10));
            inventory.setItem(11, new ItemStack(Items.SPRUCE_LOG, 4));
            inventory.setItem(12, new ItemStack(Items.LANTERN, 2));
            test.assertTrue(!build(player, center), "Built without paying for the crate");
            inventory.setItem(13, new ItemStack(BeatjapContent.AMMO_CRATE.get()));

            var obstacle = center.west(4).above();
            level.setBlockAndUpdate(obstacle, Blocks.BARREL.defaultBlockState());
            var barrel = level.getBlockEntity(obstacle);
            test.assertTrue(!build(player, center) && level.getBlockEntity(obstacle) == barrel,
                    "Blocked entrance replaced a container");
            level.removeBlock(obstacle, false);

            Consumer<BlockEvent.EntityMultiPlaceEvent> deny = event -> {
                if (event.getEntity() == player) event.setCanceled(true);
            };
            NeoForge.EVENT_BUS.addListener(BlockEvent.EntityMultiPlaceEvent.class, deny);
            try {
                test.assertTrue(!build(player, center), "Ignored cancellation");
            } finally {
                NeoForge.EVENT_BUS.unregister(deny);
            }
            var area = BlockPos.betweenClosed(center.offset(-4, 0, -4), center.offset(4, 1, 4));
            for (var pos : area) test.assertTrue(level.isEmptyBlock(pos), "Failed build left a block at " + pos);
            test.assertTrue(inventory.countItem(sandbag) == 18 && build(player, center), "Lost materials or could not build");
            int crates = 0;
            int placed = 0;
            for (var pos : area) {
                if (!level.isEmptyBlock(pos)) placed++;
                if (level.getBlockEntity(pos) instanceof AmmoCrateBlockEntity) crates++;
            }
            test.assertTrue(placed == 34 && inventory.countItem(sandbag) == 1 && player.getMainHandItem().is(paper)
                    && inventory.getNonEquipmentItems().stream().mapToInt(ItemStack::getCount).sum() == 2,
                    "Unexpected cost, duplicate blocks or consumed blueprint");
            test.assertTrue(crates == 1 && level.getBlockEntity(center.east().south(2)) instanceof AmmoCrateBlockEntity crate
                    && crate.isEmpty() && player.getUUID().equals(crate.getOwnerId()), "Expected one empty owned crate");
            test.assertTrue(level.getBlockState(center.east(4)).getValue(BlockStateProperties.HORIZONTAL_FACING) == Direction.EAST,
                    "Sandbag facing did not rotate with the layout");
            for (var pos : BlockPos.betweenClosed(center.offset(-4, 0, -1), center.offset(1, 0, 1))) {
                test.assertTrue(level.getBlockState(pos.below()).is(Blocks.STONE) && level.isEmptyBlock(pos)
                        && level.isEmptyBlock(pos.above()), "Lost ground, entry or reserved 3x3");
            }
        } finally {
            channel.finishAndReleaseAll();
        }
        test.succeed();
    }

    private static boolean build(ServerPlayer player, BlockPos center) {
        var hit = new BlockHitResult(Vec3.atBottomCenterOf(center), Direction.UP, center.below(), false);
        return player.gameMode.useItemOn(player, player.level(), player.getMainHandItem(), InteractionHand.MAIN_HAND, hit)
                .consumesAction();
    }

    private static Item item(String id) {
        return BuiltInRegistries.ITEM.getOptional(Identifier.fromNamespaceAndPath("beatjap", id)).orElseThrow();
    }
}
