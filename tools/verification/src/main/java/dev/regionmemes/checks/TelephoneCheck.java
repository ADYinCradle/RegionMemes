package dev.regionmemes.checks;

import dev.beatjap.content.BeatjapContent;
import dev.beatjap.telephone.TelephoneBlock;
import dev.beatjap.telephone.TelephoneDirectory;
import dev.beatjap.telephone.TelephoneNetwork;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.Connection;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.PacketFlow;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.CommonListenerCookie;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;

final class TelephoneCheck {
    private TelephoneCheck() {}

    static void run(GameTestHelper test) {
        var level = test.getLevel();
        var player = (ServerPlayer) test.makeMockServerPlayer(GameType.SURVIVAL);
        var connection = new Connection(PacketFlow.SERVERBOUND);
        new ServerGamePacketListenerImpl(level.getServer(), connection, player,
                CommonListenerCookie.createInitial(player.getGameProfile(), false));

        BlockPos a = new BlockPos(0, 1, 1);
        BlockPos b = new BlockPos(4, 1, 1);
        BlockPos arrival = b.south();
        test.setBlock(a.south().below(), Blocks.STONE);
        test.setBlock(arrival.below(), Blocks.STONE);
        test.setBlock(b.west().below(), Blocks.STONE);
        var telephone = BeatjapContent.FIELD_TELEPHONE.get();
        var telegraph = BeatjapContent.FIELD_TELEGRAPH_SET.get();
        test.setBlock(a, telephone.defaultBlockState().setValue(TelephoneBlock.FACING, Direction.SOUTH));
        test.setBlock(b, telegraph.defaultBlockState().setValue(TelephoneBlock.FACING, Direction.SOUTH));

        var source = TelephoneDirectory.address(level, test.absolutePos(a));
        var target = TelephoneDirectory.address(level, test.absolutePos(b));
        var directory = TelephoneDirectory.get(level);
        var namedStack = new ItemStack(telephone);
        namedStack.set(DataComponents.CUSTOM_NAME, Component.literal("A"));
        telephone.setPlacedBy(level, source.pos(), level.getBlockState(source.pos()), player, namedStack);
        telegraph.setPlacedBy(level, target.pos(), level.getBlockState(target.pos()), player, new ItemStack(telegraph));
        test.assertTrue(directory.find(source) != null && test.getBlockState(a).getValue(TelephoneBlock.CONNECTED),
                "The custom item name did not connect the telephone");
        test.assertTrue(directory.find(target) == null, "An unnamed station appeared in the network");

        Vec3 arrivalPosition = Vec3.atBottomCenterOf(test.absolutePos(arrival));
        player.snapTo(arrivalPosition);
        test.assertTrue(TelephoneNetwork.submitName(player, target, "B"), "Naming did not connect the telegraph");
        player.snapTo(Vec3.atBottomCenterOf(test.absolutePos(a.south())));
        player.getFoodData().setFoodLevel(20);

        test.assertTrue(TelephoneNetwork.travel(player, source, target), "Travel to the telegraph failed");
        test.assertTrue(player.position().equals(arrivalPosition), "Travel did not select the safe front block");
        test.assertTrue(player.getFoodData().getFoodLevel() == 18, "Travel did not charge two food points");
        test.assertTrue(!TelephoneNetwork.travel(player, target, source) && player.position().equals(arrivalPosition)
                        && player.getFoodData().getFoodLevel() == 18,
                "The cooldown did not block the return trip without charging food");

        level.destroyBlock(target.pos(), true);
        test.assertTrue(directory.find(target) == null, "Breaking the telegraph left its network entry");
        level.setBlock(source.pos(), Blocks.AIR.defaultBlockState(), Block.UPDATE_CLIENTS | Block.UPDATE_SKIP_ALL_SIDEEFFECTS);
        test.assertTrue(directory.find(source) == null, "A silent command replacement left a network entry");
        test.succeed();
    }
}
