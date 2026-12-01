package dev.regionmemes.checks;

import dev.beatjap.Beatjap;
import dev.beatjap.recruit.CombatRecord;
import dev.beatjap.recruit.PlayerRecruitData;
import dev.beatjap.soldier.FactionSoldier;
import dev.beatjap.soldier.SoldierFaction;
import dev.beatjap.soldier.SoldierTier;
import dev.beatjap.soldier.SoldierUnit;
import io.netty.channel.embedded.EmbeddedChannel;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.Connection;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.PacketFlow;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.CommonListenerCookie;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;

final class RecruitmentCheck {
    private static final BlockPos VILLAGER = new BlockPos(1, 1, 1);
    private static final BlockPos ENEMY = new BlockPos(2, 1, 1);

    private RecruitmentCheck() {}

    static void run(GameTestHelper test) {
        var bell = new BlockPos(0, 1, 0);
        test.setBlock(bell.below(), Blocks.STONE);
        test.setBlock(bell, Blocks.BELL);
        test.runAfterDelay(1, () -> checkRecruitment(test));
    }

    private static void checkRecruitment(GameTestHelper test) {
        var level = test.getLevel();
        var player = (ServerPlayer) test.makeMockServerPlayer(GameType.SURVIVAL);
        var connection = new Connection(PacketFlow.SERVERBOUND);
        var channel = new EmbeddedChannel(connection);
        try {
            new ServerGamePacketListenerImpl(level.getServer(), connection, player,
                    CommonListenerCookie.createInitial(player.getGameProfile(), false));
            checkRecruitment(test, player);
        } finally {
            channel.finishAndReleaseAll();
        }
    }

    private static void checkRecruitment(GameTestHelper test, ServerPlayer player) {
        player.snapTo(test.absoluteVec(new Vec3(0.5, 1, 1.5)));
        player.setShiftKeyDown(true);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.EMERALD, 12));
        PlayerRecruitData.setFaction(player, SoldierFaction.GUO);

        var villager = test.spawnWithNoFreeWill(EntityTypes.VILLAGER, VILLAGER);
        var name = Component.literal("Recruit test");
        villager.setCustomName(name);
        player.interactOn(villager, InteractionHand.MAIN_HAND, Vec3.ZERO);
        test.assertTrue(villager.isRemoved() && player.getMainHandItem().getCount() == 9,
                "Recruiting did not remove the villager and charge three emeralds");
        var recruit = test.findOneEntity(Beatjap.NATIONALIST_SOLDIER.get());
        test.assertTrue(recruit.getTier() == SoldierTier.PRIVATE && player.getUUID().equals(recruit.getOwnerId())
                        && name.equals(recruit.getCustomName()),
                "The named villager did not become a private under the player");

        strikeOfficer(test, recruit, EntitySpawnReason.STRUCTURE);
        test.assertTrue(CombatRecord.summary(player).score() == 5, "A recruit's structure-origin company kill should grant five points");
        strikeOfficer(test, recruit, EntitySpawnReason.SPAWN_ITEM_USE);
        test.assertTrue(CombatRecord.summary(player).score() == 5, "A spawn egg kill granted points");

        player.interactOn(recruit, InteractionHand.MAIN_HAND, Vec3.ZERO);
        test.assertTrue(recruit.getTier() == SoldierTier.PRIVATE && player.getMainHandItem().getCount() == 9,
                "A player at the base rank could pay to promote a soldier");

        player.interactOn(test.spawnWithNoFreeWill(EntityTypes.VILLAGER, VILLAGER), InteractionHand.MAIN_HAND, Vec3.ZERO);
        var surplus = test.spawnWithNoFreeWill(EntityTypes.VILLAGER, VILLAGER);
        player.interactOn(surplus, InteractionHand.MAIN_HAND, Vec3.ZERO);
        test.assertTrue(surplus.isAlive() && CombatRecord.summary(player).troops() == 2 && player.getMainHandItem().getCount() == 6,
                "A player could recruit or pay beyond the troop limit");

        recruit.kill(test.getLevel());
        test.assertTrue(CombatRecord.summary(player).troops() == 1, "A dead recruit still occupied a troop slot");
        test.succeed();
    }

    private static void strikeOfficer(GameTestHelper test, FactionSoldier recruit, EntitySpawnReason reason) {
        var level = test.getLevel();
        var type = Beatjap.JAPANESE_SOLDIER.get();
        FactionSoldier enemy;
        if (reason == EntitySpawnReason.STRUCTURE) {
            enemy = type.create(level, reason);
            enemy.snapTo(test.absolutePos(ENEMY), 0.0F, 0.0F);
            test.assertTrue(level.addFreshEntity(enemy), "The structure officer did not spawn");
        } else {
            enemy = type.spawn(level, test.absolutePos(ENEMY), reason);
        }
        var unit = SoldierUnit.find(level.registryAccess(), SoldierFaction.RI, SoldierTier.COMPANY).orElseThrow();
        enemy.setSpawnUnit(unit.key().identifier());
        enemy.setHealth(1.0F);
        test.assertTrue(recruit.doHurtTarget(level, enemy) && enemy.isDeadOrDying(), "The recruit did not kill the officer");
    }
}
