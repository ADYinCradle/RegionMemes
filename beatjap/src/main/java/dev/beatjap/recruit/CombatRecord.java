package dev.beatjap.recruit;

import dev.beatjap.recruit.RecruitConfig.Rank;
import dev.beatjap.soldier.FactionSoldier;
import dev.beatjap.soldier.SoldierFaction;
import java.util.UUID;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import org.jspecify.annotations.Nullable;

public final class CombatRecord {
    private CombatRecord() {}

    static void register() {
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, CombatRecord::onDeath);
        NeoForge.EVENT_BUS.addListener(CombatRecord::onLogin);
    }

    public static Summary summary(ServerPlayer player) {
        var account = RecruitData.get(player.level()).find(player.getUUID());
        int score = account == null ? 0 : account.score;
        var rank = RecruitConfig.rank(score);
        var faction = PlayerRecruitData.faction(player);
        int limit = faction == null || rank == null ? 0 : rank.limit().get();
        return new Summary(rankName(rank, faction), score, account == null ? 0 : account.size(), limit,
                !RecruitConfig.ENFORCE_LIMIT.get());
    }

    public static void set(ServerPlayer player, int score) {
        var account = RecruitData.get(player.level()).account(player.getUUID());
        update(account, Math.max(0, score), player);
    }

    private static void onDeath(LivingDeathEvent event) {
        if (!(event.getEntity() instanceof FactionSoldier victim) || !(victim.level() instanceof ServerLevel level)) {
            return;
        }
        var data = RecruitData.get(level);
        UUID victimOwner = victim.getOwnerId();
        if (victimOwner != null) {
            var account = data.find(victimOwner);
            if (account != null) {
                account.remove(victim.getUUID());
            }
        }

        var tier = victim.getTier();
        if (tier == null || !countsForRecord(victim)) {
            return;
        }
        Entity killer = event.getSource().getEntity();
        ServerPlayer player;
        RecruitData.Account account;
        if (killer instanceof ServerPlayer attacker) {
            player = attacker;
            account = data.find(player.getUUID());
        } else if (killer instanceof FactionSoldier soldier && soldier.getOwnerId() != null) {
            UUID owner = soldier.getOwnerId();
            player = level.getServer().getPlayerList().getPlayer(owner);
            account = data.find(owner);
        } else {
            return;
        }
        if (account == null) {
            return;
        }
        var faction = player == null ? account.faction : PlayerRecruitData.faction(player);
        if (faction != null && faction.isEnemyOf(victim.getCombatFaction())) {
            int weight = RecruitConfig.KILL_WEIGHTS.get(tier).get();
            if (weight > 0) {
                update(account, (int) Math.min((long) account.score + weight, Integer.MAX_VALUE), player);
            }
        }
    }

    private static boolean countsForRecord(FactionSoldier soldier) {
        EntitySpawnReason reason = soldier.getRecruitSpawnReason();
        if (reason == null || EntitySpawnReason.isSpawner(reason)) {
            return false;
        }
        return switch (reason) {
            case SPAWN_ITEM_USE, DISPENSER, COMMAND, LOAD, DIMENSION_TRAVEL -> false;
            default -> true;
        };
    }

    private static void update(RecruitData.Account account, int score, @Nullable ServerPlayer player) {
        var previous = RecruitConfig.rank(account.score);
        var current = RecruitConfig.rank(score);
        account.setScore(score);
        if (account.faction != null && current != null
                && (previous == null || current.tier().ordinal() > previous.tier().ordinal())) {
            if (player == null) {
                account.setPendingPromotion(true);
            } else {
                promoted(player, current, account.faction);
            }
        }
    }

    private static void onLogin(PlayerEvent.PlayerLoggedInEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            var faction = PlayerRecruitData.faction(player);
            if (faction == null) {
                return;
            }
            var account = RecruitData.get(player.level()).account(player.getUUID());
            account.setFaction(faction);
            if (account.pendingPromotion) {
                account.setPendingPromotion(false);
                var rank = RecruitConfig.rank(account.score);
                if (rank != null) {
                    promoted(player, rank, faction);
                }
            }
        }
    }

    private static void promoted(ServerPlayer player, Rank rank, SoldierFaction faction) {
        player.sendSystemMessage(Recruitment.text("rank_up", rankName(rank, faction)));
    }

    private static Component rankName(@Nullable Rank rank, @Nullable SoldierFaction faction) {
        if (rank == null || faction == null) {
            return Recruitment.text("unassigned");
        }
        String name = rank.names().get(faction).get();
        return Component.translatableWithFallback(name, name);
    }

    public record Summary(Component rank, int score, int troops, int limit, boolean unlimited) {
        public Component message() {
            return Recruitment.text("summary", rank, score, troops, unlimited ? Recruitment.text("unlimited") : limit);
        }
    }
}
