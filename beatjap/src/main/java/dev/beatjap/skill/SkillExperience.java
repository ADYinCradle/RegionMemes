package dev.beatjap.skill;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.beatjap.Beatjap;
import dev.beatjap.battle.JapaneseBattles;
import dev.beatjap.recruit.PlayerRecruitData;
import dev.beatjap.soldier.FactionSoldier;
import java.util.ArrayList;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.util.ExtraCodecs;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.util.FakePlayer;

public final class SkillExperience extends SavedData {
    private static final SavedDataType<SkillExperience> TYPE = new SavedDataType<>(
            Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "skill_record"), () -> new SkillExperience(0),
            ExtraCodecs.NON_NEGATIVE_INT.fieldOf("highest").codec().xmap(SkillExperience::new, data -> data.highest));
    private int highest;

    private SkillExperience(int highest) {
        this.highest = highest;
    }

    public static float recordHit(ServerPlayer player, FactionSoldier soldier, DamageSource source,
            float contribution, float lost, boolean killed) {
        if (!personalHit(player, source, soldier)) return contribution;
        contribution += lost;
        if (killed && contribution >= soldier.getMaxHealth() / 2) award(player, soldier);
        return contribution;
    }

    private static boolean personalHit(ServerPlayer player, DamageSource source, FactionSoldier soldier) {
        if (player instanceof FakePlayer || soldier.isAlliedTo(player)) return false;
        var side = PlayerRecruitData.faction(player);
        var enemy = soldier.getFaction();
        if (!(side == null ? enemy.attacksPlayers() : side.isEnemyOf(enemy))) return false;
        // Custom player strikes may omit the direct entity to suppress held-item effects.
        return source.is(DamageTypeTags.IS_PLAYER_ATTACK)
                || source.isDirect() && source.is(DamageTypeTags.IS_PROJECTILE)
                || source.getDirectEntity() instanceof Projectile projectile && projectile.getOwner() == player;
    }

    private static void award(ServerPlayer player, FactionSoldier soldier) {
        var tier = soldier.getTier();
        if (tier == null) return;
        var progress = SkillProgress.get(player);
        int cap = SkillProgress.required(SkillProgress.LIMIT);
        if (progress.experience() >= cap) return;

        var reason = soldier.getRecruitSpawnReason();
        if (reason == EntitySpawnReason.EVENT) {
            if (!JapaneseBattles.isRandomMember(player.level(), soldier)) return;
        } else {
            if (reason != EntitySpawnReason.NATURAL && reason != EntitySpawnReason.STRUCTURE
                    && reason != EntitySpawnReason.CHUNK_GENERATION && reason != EntitySpawnReason.PATROL) return;
            if (!countLocalKill(player, soldier.position())) return;
        }

        int base = switch (tier) {
            case PRIVATE -> 1;
            case SQUAD -> 3;
            case COMPANY -> 10;
            case DIVISION -> 100;
        };
        var record = player.level().getServer().overworld().getDataStorage().computeIfAbsent(TYPE);
        long afterBase = (long) progress.experience() + base;
        long extra = Math.clamp(record.highest - afterBase, 0, 2 * base);
        int total = (int) Math.min(cap, afterBase + extra);
        player.setData(Skills.PROGRESS, new SkillProgress(total, progress.allocation()));
        if (total > record.highest) {
            record.highest = total;
            record.setDirty();
        }
    }

    private static boolean countLocalKill(ServerPlayer player, Vec3 pos) {
        var level = player.level();
        long now = level.getGameTime();
        var recent = player.getData(Skills.RECENT);
        recent.removeIf(kill -> now - kill.time >= 12000);
        int nearby = 0;
        for (var kill : recent) {
            if (kill.dimension == level.dimension() && kill.pos.distanceToSqr(pos) <= 24 * 24 && ++nearby == 8) {
                return false;
            }
        }
        recent.add(new Kill(level.dimension(), pos, now));
        return true;
    }

    record Kill(ResourceKey<Level> dimension, Vec3 pos, long time) {
        private static final Codec<Kill> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Level.RESOURCE_KEY_CODEC.fieldOf("dimension").forGetter(Kill::dimension),
                Vec3.CODEC.fieldOf("position").forGetter(Kill::pos),
                Codec.LONG.fieldOf("time").forGetter(Kill::time)
        ).apply(instance, Kill::new));
        static final Codec<ArrayList<Kill>> LIST = CODEC.listOf().xmap(ArrayList::new, kills -> kills);
    }
}
