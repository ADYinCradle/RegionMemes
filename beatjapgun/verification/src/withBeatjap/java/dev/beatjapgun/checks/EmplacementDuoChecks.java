package dev.beatjapgun.checks;

import com.mojang.authlib.GameProfile;
import dev.beatjap.recruit.PlayerRecruitData;
import dev.beatjap.soldier.SoldierFaction;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.emplaced.Emplacements;
import dev.beatjapgun.industry.AmmoPressBlockEntity;
import dev.beatjapgun.industry.AmmoPressMenu;
import io.netty.channel.embedded.EmbeddedChannel;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.gametest.framework.GameTestInfo;
import net.minecraft.gametest.framework.GameTestListener;
import net.minecraft.gametest.framework.GameTestRunner;
import net.minecraft.network.Connection;
import net.minecraft.network.protocol.PacketFlow;
import net.minecraft.network.protocol.game.ClientboundContainerSetContentPacket;
import net.minecraft.network.protocol.game.ClientboundContainerSetDataPacket;
import net.minecraft.network.protocol.game.ClientboundRemoveEntitiesPacket;
import net.minecraft.network.protocol.game.ClientboundSetPassengersPacket;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.CommonListenerCookie;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.common.util.FakePlayer;
import net.neoforged.neoforge.network.registration.NetworkRegistry;
import net.neoforged.neoforge.registries.RegisterEvent;

@EventBusSubscriber(modid = "beatjapgun_checks")
public final class EmplacementDuoChecks {
    private static final BlockPos MAXIM = new BlockPos(3, 1, 2), MORTAR = MAXIM.north(2);

    @SubscribeEvent
    public static void register(RegisterEvent event) {
        event.register(Registries.TEST_FUNCTION, Identifier.parse("beatjapgun_checks:emplacement_duo"),
                () -> EmplacementDuoChecks::run);
        event.register(Registries.TEST_FUNCTION, Identifier.parse("beatjapgun_checks:emplacement_capture"),
                () -> EmplacementDuoChecks::capture);
        event.register(Registries.TEST_FUNCTION, Identifier.parse("beatjapgun_checks:emplacement_crew"),
                () -> EmplacementCrewChecks::run);
        event.register(Registries.TEST_FUNCTION, Identifier.parse("beatjapgun_checks:emplacement_supply"),
                () -> EmplacementCrewChecks::supply);
        event.register(Registries.TEST_FUNCTION, Identifier.parse("beatjapgun_checks:emplacement_actors"),
                () -> EmplacementCrewChecks::actors);
    }

    private static void capture(GameTestHelper test) {
        var at = new BlockPos(3, 1, 2);
        var station = EmplacementChecks.deployLarge(test, at, "type92_infantry_gun");
        var player = new FakePlayer(test.getLevel(), new GameProfile(UUID.randomUUID(), "collector"));
        PlayerRecruitData.setFaction(player, SoldierFaction.GONG);
        player.snapTo(Vec3.atBottomCenterOf(station.getBlockPos().west(2)));
        player.setShiftKeyDown(true);
        var expected = station.equipment();
        test.assertTrue(Armory.id("type92_infantry_gun").equals(expected.get(DataComponents.ITEM_MODEL)),
                "Ordinary kit uses its own model");
        expected.set(DataComponents.ITEM_MODEL, Armory.id("type92_infantry_gun_balu"));
        for (int tick = 60; tick <= 80; tick += 4) test.runAfterDelay(tick, () -> test.useBlock(at, player));
        test.runAfterDelay(81, () -> {
            test.assertTrue(ItemStack.matches(expected, player.getMainHandItem()), "Capture changes only the model");
            test.assertTrue(EmplacementChecks.place(test, at, player, player.getMainHandItem()), "Redeploy the captured kit");
            player.gameMode.destroyBlock(test.absolutePos(at.east()));
            var drops = test.getEntities(EntityTypes.ITEM);
            test.assertTrue(drops.size() == 1 && ItemStack.matches(expected, drops.getFirst().getItem()),
                    "Mining a side cell returns only the captured kit");
            test.succeed();
        });
    }

    // Vanilla's in-level helper gives every player the same scoreboard name and creative game mode.
    static ServerPlayer join(GameTestHelper test, String name, Vec3 position) {
        var level = test.getLevel();
        var cookie = CommonListenerCookie.createInitial(new GameProfile(UUID.randomUUID(), name), false);
        var player = new ServerPlayer(level.getServer(), level, cookie.gameProfile(), cookie.clientInformation());
        player.setPos(position);
        var connection = new Connection(PacketFlow.SERVERBOUND);
        new EmbeddedChannel(connection);
        level.getServer().getPlayerList().placeNewPlayer(connection, player, cookie);
        player.connection.markClientLoaded();
        player.setGameMode(GameType.SURVIVAL);
        NetworkRegistry.onMinecraftRegister(connection, Set.of(Armory.ShotRecoil.TYPE.id()));
        return player;
    }

    private static void checkExit(GameTestHelper test, ServerPlayer player, int seat) {
        var channel = (EmbeddedChannel) player.connection.getConnection().channel();
        channel.flushOutbound();
        var packets = new ArrayList<String>();
        for (var packet : channel.outboundMessages()) {
            if (packet instanceof ClientboundSetPassengersPacket update && update.getVehicle() == seat)
                packets.add(update.getPassengers().length == 0 ? "exit" : "ride");
            if (packet instanceof ClientboundRemoveEntitiesPacket removal && removal.entityIds().contains(seat))
                packets.add("remove");
        }
        test.assertTrue(packets.contains("ride")
                        && packets.lastIndexOf("ride") < packets.indexOf("exit")
                        && packets.lastIndexOf("exit") < packets.indexOf("remove"),
                "The rider must receive the empty passenger list before seat removal, got " + packets);
        test.assertTrue(player.level().noCollision(player), "Dismount put the rider inside the station");
    }

    private static void takeOutput(GameTestHelper test, ServerPlayer player, AmmoPressBlockEntity press) {
        player.openMenu(press);
        var menu = (AmmoPressMenu) player.containerMenu;
        var view = new AmmoPressMenu(menu.containerId, player.getInventory());
        var channel = (EmbeddedChannel) player.connection.getConnection().channel();
        channel.flushOutbound();
        int output = AmmoPressBlockEntity.OUTPUT;
        for (var packet : channel.outboundMessages()) {
            if (packet instanceof ClientboundContainerSetDataPacket data && data.getContainerId() == menu.containerId)
                view.setData(data.getId(), data.getValue());
            if (packet instanceof ClientboundContainerSetContentPacket content && content.containerId() == menu.containerId)
                view.getSlot(output).set(content.items().get(output));
        }
        test.assertTrue(view.energy() == press.energyStorage().getAmountAsInt() && view.progress() == menu.progress()
                && ItemStack.matches(view.getSlot(output).getItem(), press.getItem(output)),
                "Press packets disagree with the server on energy, progress or output");
        menu.clicked(output, 0, ContainerInput.SWAP, player);
        player.closeContainer();
    }

    private static void run(GameTestHelper test) {
        var level = test.getLevel();
        for (var pos : BlockPos.betweenClosed(0, 0, 0, 7, 0, 4)) test.setBlock(pos, Blocks.STONE);
        var press = AmmoPressChecks.loadPress(test, 4);
        var battery = PowerGridChecks.placeBattery(test, test.relativePos(press.getBlockPos()).west(), 1500);
        var maxim = EmplacementChecks.setup(test, MAXIM, "maxim_type24", 0);
        var mortar = EmplacementChecks.setup(test, MORTAR, "mortar_82", 1);
        var ground = MORTAR.east(13).below();
        var stop = MAXIM.east(11).above();
        test.setBlock(ground, Blocks.BEDROCK);
        test.setBlock(stop, Blocks.BEDROCK);
        var aim = Vec3.atCenterOf(test.absolutePos(stop));
        var supply = test.absoluteVec(new Vec3(5.5, 1, 1.5));
        var witness = SuppressionChecks.cow(test, new Vec3(6.5, 1.25, 3.5));
        var first = join(test, "FactoryA", Vec3.atBottomCenterOf(test.absolutePos(MORTAR.west())));
        var second = join(test, "FactoryB", supply);
        var board = level.getScoreboard();
        var team = board.addPlayerTeam("duo_" + first.getId());
        var players = List.of(first, second);
        test.testInfo.addListener(new GameTestListener() {
            private void cleanup() {
                board.removePlayerTeam(team);
                for (var player : players) {
                    level.getServer().getPlayerList().remove(player);
                    player.connection.resumeFlushing();
                    ((EmbeddedChannel) player.connection.getConnection().channel()).finishAndReleaseAll();
                }
                witness.discard();
            }
            @Override public void testStructureLoaded(GameTestInfo info) {}
            @Override public void testPassed(GameTestInfo info, GameTestRunner runner) { cleanup(); }
            @Override public void testFailed(GameTestInfo info, GameTestRunner runner) { cleanup(); }
            @Override public void testAddedForRerun(GameTestInfo info, GameTestInfo copy, GameTestRunner runner) {}
        });
        for (var player : players) board.addPlayerToTeam(player.getScoreboardName(), team);
        test.assertTrue(level.isPvpAllowed() && first.isAlliedTo(second) && players.stream().allMatch(p -> p.gameMode().isSurvival()),
                "The team must be the source of player immunity");
        SkillLinkChecks.invest(second);

        test.runAfterDelay(14, () -> takeOutput(test, second, press));
        test.runAfterDelay(31, () -> {
            test.useBlock(MORTAR, first);
            int seat = first.getVehicle().getId();
            SuppressionChecks.fire(first, Vec3.atBottomCenterOf(test.absolutePos(ground.above())));
            test.runAfterDelay(4, () -> checkExit(test, first, seat));
        });
        test.runAfterDelay(32, () -> {
            SuppressionChecks.effects(test, second, 0, 0);
            SuppressionChecks.effects(test, witness, 110, 0);
            first.setShiftKeyDown(true);
        });
        test.runAfterDelay(36, () -> {
            first.setShiftKeyDown(false);
            test.useBlock(MAXIM, first);
            test.useBlock(MAXIM, second);
            test.assertTrue(maxim.reloading() && press.getItem(AmmoPressBlockEntity.OUTPUT).getCount() == 32,
                    "The press must still be running during the first transfer");
        });
        test.runAfterDelay(62, () -> {
            test.assertTrue(maxim.rounds() == 16 && second.getMainHandItem().isEmpty(), "First batch not delivered");
            takeOutput(test, second, press);
            test.useBlock(MAXIM, second);
            test.assertTrue(maxim.reloading(), "Second transfer did not start");
        });
        test.runAfterDelay(63, () -> SuppressionChecks.fire(first, aim));
        test.runAfterDelay(66, () -> {
            SuppressionChecks.fire(first, aim);
            first.setShiftKeyDown(true);
        });
        test.runAfterDelay(70, () -> {
            first.setShiftKeyDown(false);
            second.getInventory().setSelectedSlot(1);
            test.useBlock(MAXIM, second);
            first.snapTo(supply);
            test.assertTrue(maxim.operator() == second && !first.isPassenger() && !maxim.reloading()
                    && test.getEntities(Emplacements.SEAT.get()).size() == 1, "Handover left a stale seat or transfer");
            SuppressionChecks.fire(second, aim);
        });
        // The third pass spans both operators. The earlier nausea must keep counting down.
        test.runAfterDelay(71, () -> SuppressionChecks.effects(test, witness, 71, 26));
        test.runAfterDelay(73, () -> SuppressionChecks.fire(second, aim));
        test.runAfterDelay(76, () -> SuppressionChecks.fire(second, aim));
        test.runAfterDelay(78, () -> {
            SuppressionChecks.effects(test, first, 0, 0);
            int a = first.getInventory().countItem(Armory.RIFLE_AMMO.get());
            int b = second.getInventory().countItem(Armory.RIFLE_AMMO.get());
            var drops = test.getEntities(EntityTypes.ITEM);
            test.assertTrue(mortar.rounds() == 0 && maxim.rounds() == 11 && a == 0 && b == 48 && drops.isEmpty(),
                    "Expected 0/11 in stations and 0/48 in inventories, got " + mortar.rounds() + "/" + maxim.rounds()
                            + " and " + a + "/" + b + ", drops " + drops.stream().map(item -> item.getItem()).toList());
            test.assertTrue(press.isEmpty() && !press.isDamaged() && !battery.isDamaged()
                    && press.energyStorage().getAmountAsInt() + battery.energyStorage().getAmountAsInt() == 300,
                    "Expected four powered batches and 300 FE left in the factory");
            test.succeed();
        });
    }
}
