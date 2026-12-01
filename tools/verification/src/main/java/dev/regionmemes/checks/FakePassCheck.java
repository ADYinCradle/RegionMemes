package dev.regionmemes.checks;

import dev.beatjap.Beatjap;
import dev.beatjap.content.BeatjapContent;
import dev.beatjap.soldier.FactionSoldier;
import dev.beatjap.soldier.SoldierFaction;
import dev.beatjap.soldier.SquadSpawner;
import io.netty.channel.embedded.EmbeddedChannel;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.gametest.framework.GameTestInfo;
import net.minecraft.gametest.framework.GameTestListener;
import net.minecraft.gametest.framework.GameTestRunner;
import net.minecraft.network.Connection;
import net.minecraft.network.protocol.PacketFlow;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.CommonListenerCookie;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.neoforged.fml.ModList;
import net.neoforged.fml.event.config.ModConfigEvent;
import net.neoforged.neoforge.common.ModConfigSpec;

final class FakePassCheck {
    private static ModConfigSpec patrolConfig;

    private FakePassCheck() {}

    static void listenForConfig() {
        ModList.get().getModContainerById(Beatjap.MOD_ID).orElseThrow().getEventBus()
                .addListener((ModConfigEvent.Loading event) -> {
                    if (event.getConfig().getFileName().equals("beatjap-squads-server.toml")) {
                        patrolConfig = (ModConfigSpec) event.getConfig().getSpec();
                    }
                });
    }

    static void run(GameTestHelper test) {
        for (int x = 0; x <= 4; x++) {
            for (int z = 0; z <= 4; z++) {
                test.setBlock(new BlockPos(x, 0, z), Blocks.STONE);
            }
        }
        var level = test.getLevel();
        ModConfigSpec.DoubleValue chance = patrolConfig.getValues().get("fake_pass_detection_chance");
        ModConfigSpec.BooleanValue confiscate = patrolConfig.getValues().get("fake_pass_confiscate");
        double oldChance = chance.get();
        boolean oldConfiscate = confiscate.get();
        var player = (ServerPlayer) test.makeMockServerPlayer(GameType.SURVIVAL);
        var connection = new Connection(PacketFlow.SERVERBOUND);
        var channel = new EmbeddedChannel(connection);
        var playerList = level.getServer().getPlayerList();
        playerList.placeNewPlayer(connection, player, CommonListenerCookie.createInitial(player.getGameProfile(), false));
        var squad = new ArrayList<FactionSoldier>();
        Runnable cleanup = () -> {
            chance.set(oldChance);
            confiscate.set(oldConfiscate);
            squad.forEach(FactionSoldier::discard);
            playerList.remove(player);
            channel.finishAndReleaseAll();
        };
        test.testInfo.addListener(new GameTestListener() {
            @Override public void testStructureLoaded(GameTestInfo info) {}
            @Override public void testPassed(GameTestInfo info, GameTestRunner runner) { cleanup.run(); }
            @Override public void testFailed(GameTestInfo info, GameTestRunner runner) { cleanup.run(); }
            @Override public void testAddedForRerun(GameTestInfo info, GameTestInfo rerun, GameTestRunner runner) {}
        });

        player.snapTo(test.absoluteVec(new Vec3(4.5, 1, 4.5)));
        test.assertTrue(player.canBeSeenAsEnemy() && level.players().contains(player), "The survival player is not available to target");
        player.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(BeatjapContent.LIANGMIN_PASS_FAKE.get()));
        chance.set(0.0);
        confiscate.set(false);
        replaceSquad(test, squad);

        test.startSequence()
                .thenExecuteFor(50, () -> test.assertTrue(squad.stream().noneMatch(member -> member.getTarget() == player),
                        "A patrol targeted the offhand pass holder at zero detection chance"))
                .thenExecute(() -> chance.set(1.0))
                .thenExecuteFor(30, () -> test.assertTrue(squad.stream().noneMatch(member -> member.getTarget() == player),
                        "A patrol rerolled a cleared encounter during its cooldown"))
                .thenExecute(() -> test.assertTrue(squad.getFirst().hurtServer(level, level.damageSources().playerAttack(player), 1.0F),
                        "The player did not land the first hit"))
                .thenWaitUntil(() -> assertTarget(test, squad, player, "The patrol ignored a pass holder who attacked first"))
                .thenExecute(() -> {
                    player.getInventory().setItem(15, new ItemStack(BeatjapContent.LIANGMIN_PASS_FAKE.get()));
                    confiscate.set(true);
                    replaceSquad(test, squad);
                })
                .thenWaitUntil(() -> {
                    test.assertTrue(player.getInventory().getItem(15).isEmpty(), "The patrol did not detect and confiscate the carried pass");
                    test.assertTrue(player.getOffhandItem().is(BeatjapContent.LIANGMIN_PASS_FAKE.get()), "The patrol took the spare pass");
                    assertTarget(test, squad, player, "The patrol did not target the detected player carrying a spare pass");
                })
                .thenExecute(() -> {
                    player.setItemInHand(InteractionHand.OFF_HAND, ItemStack.EMPTY);
                    replaceSquad(test, squad);
                })
                .thenWaitUntil(() -> assertTarget(test, squad, player, "The patrol did not target a player without a pass"))
                .thenSucceed();
    }

    private static void replaceSquad(GameTestHelper test, List<FactionSoldier> squad) {
        squad.forEach(FactionSoldier::discard);
        squad.clear();
        squad.addAll(SquadSpawner.spawn(test.getLevel(), test.absolutePos(new BlockPos(2, 1, 2)), 3, SoldierFaction.RI));
        test.assertTrue(squad.size() == 3, "Could not spawn the test patrol");
        squad.forEach(member -> member.getAttribute(Attributes.MOVEMENT_SPEED).setBaseValue(0.0));
    }

    private static void assertTarget(GameTestHelper test, List<FactionSoldier> squad, ServerPlayer player, String message) {
        test.assertTrue(squad.stream().allMatch(member -> member.getTarget() == player), message);
    }
}
