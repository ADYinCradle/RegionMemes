package dev.regionmemes.checks;

import dev.beatjap.content.AmmoCrateBlockEntity;
import dev.beatjap.content.BeatjapContent;
import io.netty.channel.embedded.EmbeddedChannel;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.Connection;
import net.minecraft.network.protocol.PacketFlow;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.CommonListenerCookie;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.world.inventory.ChestMenu;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.HopperBlockEntity;
import net.minecraft.world.phys.Vec3;

final class AmmoCrateCheck {
    private AmmoCrateCheck() {}

    static void run(GameTestHelper test) {
        var level = test.getLevel();
        var block = BeatjapContent.AMMO_CRATE.get();
        var bottom = new BlockPos(2, 1, 1);
        var top = bottom.above(2);
        var pos = test.absolutePos(bottom);
        test.setBlock(top, block);
        level.removeBlockEntity(test.absolutePos(top)); // Legacy worlds have only the block state.
        var player = (ServerPlayer) test.makeMockServerPlayer(GameType.SURVIVAL);
        var connection = new Connection(PacketFlow.SERVERBOUND);
        var channel = new EmbeddedChannel(connection);
        try {
            new ServerGamePacketListenerImpl(level.getServer(), connection, player,
                    CommonListenerCookie.createInitial(player.getGameProfile(), false)).markClientLoaded();
            player.snapTo(Vec3.atBottomCenterOf(pos.south()));
            test.useBlock(top, player);
            if (!(player.containerMenu instanceof ChestMenu menu)) throw test.assertionException("Legacy crate did not open");
            var legacy = test.getBlockEntity(top, AmmoCrateBlockEntity.class);
            test.assertTrue(menu.getRowCount() == 3 && menu.getContainer() == legacy && legacy.isEmpty()
                    && legacy.getOwnerId() == null, "Legacy crate should open empty and unowned");

            var inventory = player.getInventory();
            inventory.setItem(9, new ItemStack(Items.PAPER, 8));
            menu.clicked(27, 0, ContainerInput.QUICK_MOVE, player);
            var state = test.getBlockState(top);
            test.assertTrue(inventory.getItem(9).isEmpty() && state.hasAnalogOutputSignal()
                    && state.getAnalogOutputSignal(level, legacy.getBlockPos(), Direction.NORTH) == 1,
                    "Shift-click did not fill the crate and power the comparator");

            test.setBlock(bottom, block);
            block.setPlacedBy(level, pos, test.getBlockState(bottom), player, new ItemStack(block));
            test.setBlock(bottom.above(), Blocks.HOPPER);
            var hopper = test.getBlockEntity(bottom.above(), HopperBlockEntity.class);
            HopperBlockEntity.suckInItems(level, hopper);
            menu.clicked(0, 0, ContainerInput.QUICK_MOVE, player);
            test.assertTrue(legacy.isEmpty() && inventory.countItem(Items.PAPER) == 7,
                    "The hopper should take one item and the player the rest");
            hopper.setCooldown(0);
            HopperBlockEntity.pushItemsTick(level, pos.above(), hopper.getBlockState(), hopper);

            var saved = level.getBlockEntity(pos).saveWithFullMetadata(level.registryAccess());
            level.removeBlockEntity(pos);
            var restored = BlockEntity.loadStatic(pos, test.getBlockState(bottom), saved, level.registryAccess());
            if (!(restored instanceof AmmoCrateBlockEntity crate)) throw test.assertionException("Crate failed to reload");
            level.setBlockEntity(crate);
            test.assertTrue(player.getUUID().equals(crate.getOwnerId()) && hopper.isEmpty()
                    && crate.countItem(Items.PAPER) == 1, "Reload lost ownership or the hopper delivery");
            level.destroyBlock(pos, true);
            test.assertItemEntityCountIs(block.asItem(), bottom, 1, 1);
            test.assertItemEntityCountIs(Items.PAPER, bottom, 1, 1);
            player.closeContainer();
        } finally {
            channel.finishAndReleaseAll();
        }
        test.succeed();
    }
}
