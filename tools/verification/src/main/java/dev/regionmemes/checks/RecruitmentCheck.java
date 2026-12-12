package dev.regionmemes.checks;

import dev.beatjap.Beatjap;
import dev.beatjap.recruit.CombatRecord;
import dev.beatjap.recruit.PlayerRecruitData;
import dev.beatjap.skill.SkillProgress;
import dev.beatjap.soldier.FactionSoldier;
import dev.beatjap.soldier.SoldierFaction;
import dev.beatjap.soldier.SoldierTier;
import dev.beatjap.soldier.SoldierUnit;
import io.netty.channel.embedded.EmbeddedChannel;
import java.util.List;
import java.util.function.BiConsumer;
import net.minecraft.core.BlockPos;
import net.minecraft.core.GlobalPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.Connection;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.PacketFlow;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.CommonListenerCookie;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.neoforged.fml.ModList;
import net.neoforged.fml.event.config.ModConfigEvent;
import net.neoforged.neoforge.common.ModConfigSpec;

final class RecruitmentCheck {
    private static final BlockPos VILLAGER = new BlockPos(1, 1, 1);
    private static final BlockPos ENEMY = new BlockPos(2, 1, 1);
    private static ModConfigSpec recruitConfig;

    private RecruitmentCheck() {}

    static void listenForConfig() {
        ModList.get().getModContainerById(Beatjap.MOD_ID).orElseThrow().getEventBus()
                .addListener((ModConfigEvent.Loading event) -> {
                    if (event.getConfig().getFileName().equals("beatjap-recruit-server.toml")) {
                        recruitConfig = (ModConfigSpec) event.getConfig().getSpec();
                    }
                });
    }

    static void run(GameTestHelper test) {
        runWithRecruiter(test, RecruitmentCheck::checkRecruitment);
    }

    static void runArsenal(GameTestHelper test) {
        runWithRecruiter(test, RecruitmentCheck::checkArsenalRecruitment);
    }

    private static void runWithRecruiter(GameTestHelper test, BiConsumer<GameTestHelper, ServerPlayer> check) {
        var bell = new BlockPos(0, 1, 0);
        test.setBlock(bell.below(), Blocks.STONE);
        test.setBlock(bell, Blocks.BELL);
        test.runAfterDelay(1, () -> withRecruiter(test, check));
    }

    private static void withRecruiter(GameTestHelper test, BiConsumer<GameTestHelper, ServerPlayer> check) {
        var level = test.getLevel();
        var player = (ServerPlayer) test.makeMockServerPlayer(GameType.SURVIVAL);
        var connection = new Connection(PacketFlow.SERVERBOUND);
        var channel = new EmbeddedChannel(connection);
        try {
            new ServerGamePacketListenerImpl(level.getServer(), connection, player,
                    CommonListenerCookie.createInitial(player.getGameProfile(), false));
            player.snapTo(test.absoluteVec(new Vec3(0.5, 1, 1.5)));
            player.setShiftKeyDown(true);
            player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.EMERALD, 12));
            PlayerRecruitData.setFaction(player, SoldierFaction.GUO);
            check.accept(test, player);
        } finally {
            channel.finishAndReleaseAll();
        }
        test.succeed();
    }

    private static void checkRecruitment(GameTestHelper test, ServerPlayer player) {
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
        test.assertTrue(SkillProgress.get(player).experience() == 0, "A recruit earned personal experience for its owner");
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
    }

    private static void checkArsenalRecruitment(GameTestHelper test, ServerPlayer player) {
        ModConfigSpec.BooleanValue requireUnemployed = recruitConfig.getValues().get("require_unemployed");
        boolean previous = requireUnemployed.get();
        try {
            requireUnemployed.set(false);
            var level = test.getLevel();
            var worker = test.spawnWithNoFreeWill(EntityTypes.VILLAGER, VILLAGER);
            var profession = ResourceKey.create(Registries.VILLAGER_PROFESSION,
                    Identifier.fromNamespaceAndPath("beatjapgun", "arsenal_worker"));
            worker.setVillagerData(worker.getVillagerData().withProfession(level.registryAccess(), profession));
            assertRecruitmentBlocked(test, player, worker, "arsenal worker");

            var machine = BuiltInRegistries.BLOCK.getOptional(Identifier.fromNamespaceAndPath("beatjapgun", "steel_furnace"))
                    .orElseThrow();
            var machinePos = new BlockPos(2, 1, 2);
            test.setBlock(machinePos, machine);
            var site = GlobalPos.of(level.dimension(), test.absolutePos(machinePos));
            var villager = test.spawnWithNoFreeWill(EntityTypes.VILLAGER, VILLAGER);
            for (var memory : List.of(MemoryModuleType.JOB_SITE, MemoryModuleType.POTENTIAL_JOB_SITE)) {
                villager.getBrain().setMemory(memory, site);
                assertRecruitmentBlocked(test, player, villager, memory.toString());
                villager.getBrain().eraseMemory(memory);
            }
            player.interactOn(villager, InteractionHand.MAIN_HAND, Vec3.ZERO);
            test.assertTrue(villager.isRemoved() && player.getMainHandItem().getCount() == 9,
                    "An unemployed villager without a machine job site could not be recruited for three emeralds");
        } finally {
            requireUnemployed.set(previous);
        }
    }

    private static void assertRecruitmentBlocked(GameTestHelper test, ServerPlayer player, Villager villager, String reason) {
        player.interactOn(villager, InteractionHand.MAIN_HAND, Vec3.ZERO);
        test.assertTrue(villager.isAlive() && player.getMainHandItem().getCount() == 12,
                "Recruitment removed a villager or charged emeralds for " + reason);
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
