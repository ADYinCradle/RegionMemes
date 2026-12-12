package dev.beatjap.battle;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.beatjap.Beatjap;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.UUIDUtil;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;

final class BattleData extends SavedData {
    private static final Codec<BattleData> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Site.CODEC.listOf().fieldOf("sites").forGetter(data -> List.copyOf(data.sites.values())),
            Codec.unboundedMap(UUIDUtil.STRING_CODEC, Codec.LONG).fieldOf("daily_rolls").forGetter(data -> data.dailyRolls),
            Battle.CODEC.listOf().fieldOf("active").forGetter(data -> List.copyOf(data.active.values())),
            BattleDeployment.CODEC.listOf().optionalFieldOf("pending_exits", List.of())
                    .forGetter(data -> List.copyOf(data.pendingExits.values()))
    ).apply(instance, BattleData::new));
    private static final SavedDataType<BattleData> TYPE = new SavedDataType<>(
            Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "battles"),
            () -> new BattleData(List.of(), Map.of(), List.of(), List.of()), CODEC);

    final Map<Long, Site> sites = new HashMap<>();
    final Map<UUID, Battle> active = new LinkedHashMap<>();
    final Map<UUID, BattleDeployment> pendingExits = new HashMap<>();
    final List<FinishedBar> finishedBars = new ArrayList<>();
    private final Map<UUID, Long> dailyRolls;

    private BattleData(List<Site> sites, Map<UUID, Long> dailyRolls, List<Battle> active, List<BattleDeployment> exits) {
        sites.forEach(site -> this.sites.put(site.cell(), site));
        this.dailyRolls = new HashMap<>(dailyRolls);
        active.forEach(battle -> this.active.put(battle.id(), battle));
        exits.forEach(exit -> pendingExits.put(exit.member(), exit));
    }

    static BattleData get(ServerLevel level) {
        return level.getDataStorage().computeIfAbsent(TYPE);
    }

    boolean claimDailyRoll(UUID player, long day) {
        if (dailyRolls.getOrDefault(player, 0L) >= day) {
            return false;
        }
        dailyRolls.put(player, day);
        setDirty();
        return true;
    }

    record Site(long cell, BattleNames.Place name, int count, long lastDay) {
        private static final Codec<Site> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.LONG.fieldOf("cell").forGetter(Site::cell),
                BattleNames.Place.CODEC.fieldOf("name").forGetter(Site::name),
                Codec.intRange(1, Integer.MAX_VALUE).fieldOf("count").forGetter(Site::count),
                Codec.LONG.fieldOf("last_day").forGetter(Site::lastDay)
        ).apply(instance, Site::new));
    }

    record FinishedBar(ServerBossEvent bar, long removeAt) {}
}
