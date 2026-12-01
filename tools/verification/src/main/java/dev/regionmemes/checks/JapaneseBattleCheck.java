package dev.regionmemes.checks;

import dev.beatjap.Beatjap;
import dev.beatjap.battle.Battle;
import dev.beatjap.battle.JapaneseBattles;
import dev.beatjap.soldier.FactionSoldier;
import dev.beatjap.soldier.SoldierFaction;
import java.util.ArrayList;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.Connection;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.contents.TranslatableContents;
import net.minecraft.network.protocol.PacketFlow;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.CommonListenerCookie;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.attribute.EnvironmentAttributes;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.gamerules.GameRules;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.level.storage.TagValueOutput;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

final class JapaneseBattleCheck {
    private JapaneseBattleCheck() {}

    static void run(GameTestHelper test) {
        var level = test.getLevel();
        BlockPos target = test.absolutePos(new BlockPos(1, 1, 1));
        var newlyForced = new ArrayList<ChunkPos>();
        var spawnChunks = new ArrayList<ChunkPos>();
        // The debug launch still requires entity-ticking chunks in the normal spawn ring.
        ChunkPos min = ChunkPos.containing(target.offset(48, 0, -16));
        ChunkPos max = ChunkPos.containing(target.offset(80, 0, 16));
        for (int x = min.x(); x <= max.x(); x++) {
            for (int z = min.z(); z <= max.z(); z++) {
                var chunk = new ChunkPos(x, z);
                spawnChunks.add(chunk);
                if (level.setChunkForced(x, z, true)) {
                    newlyForced.add(chunk);
                }
            }
        }
        test.startSequence()
                .thenWaitUntil(() -> test.assertTrue(spawnChunks.stream()
                        .allMatch(chunk -> level.isPositionTickingWithEntitiesLoaded(chunk.pack())),
                        "Attack ring fixture did not become entity-ticking"))
                .thenExecute(() -> {
                    try {
                        checkAttacks(test, target);
                        checkVanillaRaid(test, target);
                    } finally {
                        newlyForced.forEach(chunk -> level.setChunkForced(chunk.x(), chunk.z(), false));
                    }
                })
                .thenSucceed();
    }

    private static void checkAttacks(GameTestHelper test, BlockPos target) {
        var level = test.getLevel();
        var first = start(test, target, 8);
        Component place;
        try {
            place = checkSuffix(test, first.name(), "skirmish");
            var members = level.getEntitiesOfClass(FactionSoldier.class, new AABB(target).inflate(80),
                    soldier -> first.id().equals(soldier.getBattleId()));
            test.assertTrue(members.size() == 4, "The eight-soldier attack did not deploy four in its first wave");
            var villager = EntityTypes.VILLAGER.create(level, EntitySpawnReason.COMMAND);
            test.assertTrue(members.stream().allMatch(soldier -> {
                double distance = soldier.position().subtract(Vec3.atCenterOf(target)).horizontalDistanceSqr();
                return distance >= 48 * 48 && distance <= 80 * 80
                        && soldier.getUnit().faction() == SoldierFaction.RI && soldier.isSquadMember()
                        && soldier.canAttack(villager);
            }), "First wave soldiers lack their squad or villager attack behavior, or spawned outside the ring");
            var output = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, level.registryAccess());
            members.getFirst().saveWithoutId(output);
            var saved = output.buildResult();
            members.getFirst().remove(Entity.RemovalReason.UNLOADED_TO_CHUNK);
            var restored = Beatjap.JAPANESE_SOLDIER.get().create(level, EntitySpawnReason.LOAD);
            restored.load(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), saved));
            test.assertTrue(first.id().equals(restored.getBattleId()) && restored.isSquadMember() && level.addFreshEntity(restored),
                    "The living attack member lost its saved markers or was rejected after unloading");
            test.assertTrue(JapaneseBattles.stop(level, first) && restored.isRemoved()
                            && members.stream().allMatch(FactionSoldier::isRemoved), "Stopping the attack did not remove its first wave");
            var late = Beatjap.JAPANESE_SOLDIER.get().create(level, EntitySpawnReason.LOAD);
            late.load(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), saved));
            test.assertTrue(!level.addFreshEntity(late), "A withdrawn member was allowed to rejoin after unloading");
        } finally {
            JapaneseBattles.stop(level, first);
        }

        var second = start(test, target, 20);
        try {
            var name = Component.translatable("battle.beatjap.name.battle", place);
            test.assertTrue(second.name().equals(Component.translatableWithFallback("battle.beatjap.repeat",
                    "第%3$s次%1$s", name, 2, "二")), "The same site did not produce the second named battle");
        } finally {
            JapaneseBattles.stop(level, second);
        }

        var third = start(test, target, 21);
        try {
            var repeated = (TranslatableContents) third.name().getContents();
            checkSuffix(test, (Component) repeated.getArgs()[0], "grand_battle");
        } finally {
            JapaneseBattles.stop(level, third);
        }
    }

    private static Battle start(GameTestHelper test, BlockPos target, int size) {
        var battle = JapaneseBattles.start(test.getLevel(), target, size);
        test.assertTrue(battle != null, "Starting a " + size + "-soldier attack failed");
        return battle;
    }

    private static Component checkSuffix(GameTestHelper test, Component name, String suffix) {
        var contents = (TranslatableContents) name.getContents();
        test.assertTrue(contents.getKey().equals("battle.beatjap.name." + suffix), "Wrong attack suffix: " + contents.getKey());
        return (Component) contents.getArgs()[0];
    }

    private static void checkVanillaRaid(GameTestHelper test, BlockPos target) {
        var level = test.getLevel();
        var player = (ServerPlayer) test.makeMockServerPlayer(GameType.SURVIVAL);
        new ServerGamePacketListenerImpl(level.getServer(), new Connection(PacketFlow.SERVERBOUND), player,
                CommonListenerCookie.createInitial(player.getGameProfile(), false));
        player.snapTo(Vec3.atBottomCenterOf(target));
        test.assertTrue(level.getGameRules().get(GameRules.RAIDS)
                        && level.environmentAttributes().getValue(EnvironmentAttributes.CAN_START_RAID, target),
                "Vanilla conditions would already block a raid here");
        player.setRaidOmenPosition(target);
        var omen = new MobEffectInstance(MobEffects.RAID_OMEN, 1);
        player.addEffect(omen);
        omen.tickServer(level, player, () -> {});
        test.assertTrue(player.getRaidOmenPosition() == null && level.getRaids().getNearbyRaid(target, 96) == null,
                "Raid Omen did not reach the raid entry point or started a vanilla raid");
    }
}
