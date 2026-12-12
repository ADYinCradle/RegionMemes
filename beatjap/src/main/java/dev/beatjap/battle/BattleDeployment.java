package dev.beatjap.battle;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.beatjap.soldier.FactionSoldier;
import java.util.UUID;
import java.util.function.BiConsumer;
import java.util.function.BiFunction;
import net.minecraft.core.BlockPos;
import net.minecraft.core.UUIDUtil;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.item.component.ItemContainerContents;
import net.neoforged.neoforge.capabilities.BlockCapability;
import net.neoforged.neoforge.capabilities.ItemCapability;

record BattleDeployment(UUID battle, UUID member, BlockPos anchor, boolean withdraw) {
    private static final int RETRY_TICKS = 100;
    private static final ItemCapability<BiFunction, Mob> DEPLOY =
            ItemCapability.create(Identifier.parse("beatjapgun:battle_deploy"), BiFunction.class, Mob.class);
    private static final BlockCapability<BiConsumer, UUID> EXIT =
            BlockCapability.create(Identifier.parse("beatjapgun:battle_exit"), BiConsumer.class, UUID.class);
    static final Codec<BattleDeployment> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            UUIDUtil.CODEC.fieldOf("battle").forGetter(BattleDeployment::battle),
            UUIDUtil.CODEC.fieldOf("member").forGetter(BattleDeployment::member),
            BlockPos.CODEC.fieldOf("anchor").forGetter(BattleDeployment::anchor),
            Codec.BOOL.fieldOf("withdraw").forGetter(BattleDeployment::withdraw)
    ).apply(instance, BattleDeployment::new));

    @SuppressWarnings("unchecked")
    static void place(ServerLevel level, Battle battle) {
        if (!battle.deployKits) return;
        battle.nextPlacement = level.getGameTime() + RETRY_TICKS;
        for (var post : battle.posts()) {
            if (!post.hasKit()) continue;
            var member = post.member().orElse(null);
            if (member == null || !(level.getEntity(member) instanceof FactionSoldier soldier) || !soldier.isAlive()
                    || !battle.id().equals(soldier.getBattleId())) continue;
            JapaneseBattles.tryTransferKit(level, battle.id(), member, kit -> {
                BiFunction<UUID, ItemContainerContents, BlockPos> place = DEPLOY.getCapability(kit.copyOne(), soldier);
                if (place == null) return false;
                var anchor = place.apply(battle.id(), kit);
                if (anchor == null) return false;
                battle.anchors.put(member, anchor);
                return true;
            });
        }
    }

    void exit(ServerLevel level, BattleData data) {
        // A later retreat supersedes a casualty while the anchor chunk is asleep.
        if (apply(level)) data.pendingExits.remove(member);
        else data.pendingExits.put(member, this);
    }

    @SuppressWarnings("unchecked")
    boolean apply(ServerLevel level) {
        if (level.getChunkSource().getChunkNow(anchor.getX() >> 4, anchor.getZ() >> 4) == null) return false;
        BiConsumer<UUID, Boolean> exit = level.getCapability(EXIT, anchor, battle);
        if (exit != null) exit.accept(member, withdraw);
        return true;
    }
}
