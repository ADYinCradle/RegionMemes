package dev.regionmemes.checks;

import dev.beatjap.Beatjap;
import dev.beatjap.skill.Skill;
import dev.beatjap.skill.SkillMenu;
import dev.beatjap.skill.SkillProgress;
import dev.beatjap.soldier.FactionSoldier;
import io.netty.channel.embedded.EmbeddedChannel;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.Connection;
import net.minecraft.network.protocol.PacketFlow;
import net.minecraft.network.protocol.game.ServerboundContainerButtonClickPacket;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.CommonListenerCookie;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.Tags;

final class SkillCheck {
    private SkillCheck() {}

    static void run(GameTestHelper test) {
        test.assertTrue(SkillProgress.cost(5) == 125 && SkillProgress.cost(10) == 500 && SkillProgress.cost(20) == 2000
                && SkillProgress.required(5) == 275 && SkillProgress.required(10) == 1925 && SkillProgress.required(20) == 14350,
                "Personal experience curve changed");
        var level = test.getLevel();
        var friend = (ServerPlayer) test.makeMockServerPlayer(GameType.SURVIVAL);
        var player = (ServerPlayer) test.makeMockServerPlayer(GameType.SURVIVAL);
        var clone = new ServerPlayer(level.getServer(), level, player.getGameProfile(), player.clientInformation());
        var a = connect(friend);
        var b = connect(player);
        var c = connect(clone);
        try {
            checkExperience(test, friend, player);
            openBook(test, player);
            for (int i = 0; i < 5; i++) click(player, Skill.HEALTH.ordinal());
            for (int i = 0; i < 4; i++) click(player, Skill.RESISTANCE.ordinal());
            click(player, Skill.SPEED.ordinal());
            var data = SkillProgress.get(player);
            test.assertTrue(data.spent() == 7 && data.points(Skill.RESISTANCE) == 3
                    && player.getMaxHealth() == 36 && player.getHealth() == 20, "Over-allocation or unintended healing");
            player.setHealth(35);
            player.addEffect(new MobEffectInstance(MobEffects.HEALTH_BOOST, 200, 1));
            test.assertTrue(player.getMaxHealth() == 36, "Health Boost stacked with skills");
            player.removeEffect(MobEffects.HEALTH_BOOST);
            player.addEffect(new MobEffectInstance(MobEffects.RESISTANCE, 200, 0));
            player.hurtServer(level, level.damageSources().playerAttack(friend), 10);
            test.assertTrue(player.getHealth() == 28, "Effect removal clamped health or PvP resistance stacked");
            clone.restoreFrom(player, false);
            kill(clone, enemy(test, EntitySpawnReason.PATROL));
            test.assertTrue(SkillProgress.get(clone).equals(data) && clone.getMaxHealth() == 36,
                    "Respawn lost progress, health or the eight-kill limit");
            openBook(test, clone);
            checkReset(test, clone);
        } finally {
            a.finishAndReleaseAll();
            b.finishAndReleaseAll();
            c.finishAndReleaseAll();
        }
        test.succeed();
    }

    private static EmbeddedChannel connect(ServerPlayer player) {
        var connection = new Connection(PacketFlow.SERVERBOUND);
        var channel = new EmbeddedChannel(connection);
        new ServerGamePacketListenerImpl(player.level().getServer(), connection, player,
                CommonListenerCookie.createInitial(player.getGameProfile(), false)).markClientLoaded();
        return channel;
    }

    private static void checkExperience(GameTestHelper test, ServerPlayer friend, ServerPlayer player) {
        kill(player, enemy(test, EntitySpawnReason.SPAWN_ITEM_USE));
        kill(player, enemy(test, EntitySpawnReason.EVENT));
        var owned = enemy(test, EntitySpawnReason.STRUCTURE);
        owned.setOwner(friend.getUUID());
        kill(player, owned);
        var injured = enemy(test, EntitySpawnReason.NATURAL);
        injured.setHealth(9);
        kill(player, injured);
        test.assertTrue(SkillProgress.get(player).experience() == 0, "Invalid origin, recruit or overkill credited");

        kill(friend, enemy(test, EntitySpawnReason.STRUCTURE));
        var shared = enemy(test, EntitySpawnReason.PATROL);
        shared.setSpawnUnit(Identifier.parse("beatjap:ri_company"));
        shared.setHealth(10);
        var strike = new DamageSource(test.getLevel().damageSources().playerAttack(friend).typeHolder(), null, friend);
        shared.hurtServer(test.getLevel(), strike, 6);
        shared.damageCooldownTime = 0;
        kill(player, shared);
        var leader = SkillProgress.get(friend);
        test.assertTrue(leader.experience() == 100 && leader.earned() == 3 && leader.toNext() == 50
                        && SkillProgress.get(player).experience() == 30,
                "Shared half-health kill, multi-point remainder or catch-up failed");
        for (int i = 0; i < 7; i++) kill(player, enemy(test, EntitySpawnReason.STRUCTURE));
        test.assertTrue(SkillProgress.get(player).experience() == 730, "Base XP was capped or catch-up exceeded the old record");
    }

    private static FactionSoldier enemy(GameTestHelper test, EntitySpawnReason reason) {
        var soldier = Beatjap.JAPANESE_SOLDIER.get().create(test.getLevel(), reason);
        soldier.setSpawnUnit(Identifier.parse("beatjap:ri_division"));
        soldier.snapTo(test.absolutePos(new BlockPos(2, 1, 1)), 0, 0);
        test.getLevel().addFreshEntity(soldier);
        return soldier;
    }

    private static void kill(ServerPlayer player, FactionSoldier soldier) {
        soldier.hurtServer(player.level(), player.level().damageSources().playerAttack(player), 100);
    }

    private static void openBook(GameTestHelper test, ServerPlayer player) {
        var table = new BlockPos(1, 1, 1);
        test.setBlock(table, Blocks.CRAFTING_TABLE);
        var pos = test.absolutePos(table);
        player.snapTo(test.absoluteVec(new Vec3(1.5, 1, 2.5)));
        useTable(player, pos);
        test.assertTrue(player.containerMenu instanceof SkillMenu && player.getMainHandItem().is(Items.PAPER),
                "Paper did not open the workbench skill book intact");
    }

    static void useTable(ServerPlayer player, BlockPos pos) {
        player.setShiftKeyDown(true);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.PAPER));
        player.inventoryMenu.broadcastChanges();
        player.gameMode.useItemOn(player, player.level(), player.getMainHandItem(), InteractionHand.MAIN_HAND,
                new BlockHitResult(Vec3.atCenterOf(pos), Direction.UP, pos, false));
    }

    private static void click(ServerPlayer player, int button) {
        player.connection.handleContainerButtonClick(new ServerboundContainerButtonClickPacket(player.containerMenu.containerId, button));
    }

    private static void checkReset(GameTestHelper test, ServerPlayer player) {
        var ingot = BuiltInRegistries.ITEM.getTagOrEmpty(Tags.Items.INGOTS_NETHERITE).iterator().next().value();
        var inventory = player.getInventory();
        inventory.setItem(1, new ItemStack(Items.NETHER_STAR, 2));
        inventory.setItem(2, new ItemStack(ingot, 7));
        click(player, SkillMenu.REQUEST);
        click(player, SkillMenu.CONFIRM);
        test.assertTrue(inventory.countItem(Items.NETHER_STAR) == 2 && inventory.countItem(ingot) == 7
                && ((SkillMenu) player.containerMenu).missingMaterials(), "Partial fee charged");
        inventory.setItem(3, new ItemStack(ingot, 10));
        player.setHealth(33);
        click(player, SkillMenu.CONFIRM);
        click(player, SkillMenu.REQUEST);
        test.assertTrue(player.getHealth() == 33 && ((SkillMenu) player.containerMenu).confirming(), "Reset without confirmation");
        click(player, SkillMenu.CONFIRM);
        click(player, SkillMenu.CONFIRM);
        var data = SkillProgress.get(player);
        test.assertTrue(inventory.countItem(Items.NETHER_STAR) == 1 && inventory.countItem(ingot) == 9
                && data.available() == 7 && data.experience() == 730 && player.getMaxHealth() == 20, "Reset fee or refund incorrect");
        click(player, Skill.HEALTH.ordinal());
        click(player, Skill.SPEED.ordinal());
        player.addEffect(new MobEffectInstance(MobEffects.SPEED, 200, 0));
        var speed = player.getAttribute(Attributes.MOVEMENT_SPEED);
        test.assertTrue(player.getHealth() == 20 && player.getMaxHealth() == 24
                && Math.abs(speed.getValue() / speed.getBaseValue() - 1.2) < 0.0001, "Reset healed or speed stacked");
    }
}
