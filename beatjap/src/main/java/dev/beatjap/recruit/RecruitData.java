package dev.beatjap.recruit;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.beatjap.Beatjap;
import dev.beatjap.soldier.SoldierFaction;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.UUIDUtil;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.ExtraCodecs;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;
import org.jspecify.annotations.Nullable;

final class RecruitData extends SavedData {
    private static final Codec<RecruitData> CODEC = Codec.unboundedMap(UUIDUtil.STRING_CODEC, Account.CODEC)
            .fieldOf("players").codec().xmap(RecruitData::new, data -> data.accounts);
    private static final SavedDataType<RecruitData> TYPE = new SavedDataType<>(
            Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "recruits"), () -> new RecruitData(Map.of()), CODEC);

    private final Map<UUID, Account> accounts;

    private RecruitData(Map<UUID, Account> accounts) {
        this.accounts = new HashMap<>(accounts);
        this.accounts.values().forEach(account -> account.data = this);
    }

    static RecruitData get(ServerLevel level) {
        return level.getServer().overworld().getDataStorage().computeIfAbsent(TYPE);
    }

    @Nullable Account find(UUID owner) {
        return accounts.get(owner);
    }

    Account account(UUID owner) {
        return accounts.computeIfAbsent(owner, id -> {
            Account account = new Account(Optional.empty(), 0, Set.of(), false);
            account.data = this;
            return account;
        });
    }

    static final class Account {
        private static final Codec<Account> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                SoldierFaction.CODEC.optionalFieldOf("faction").forGetter(account -> Optional.ofNullable(account.faction)),
                ExtraCodecs.NON_NEGATIVE_INT.optionalFieldOf("score", 0).forGetter(account -> account.score),
                UUIDUtil.CODEC_SET.optionalFieldOf("soldiers", Set.of()).forGetter(account -> account.soldiers),
                Codec.BOOL.optionalFieldOf("pending_promotion", false).forGetter(account -> account.pendingPromotion)
        ).apply(instance, Account::new));

        private RecruitData data;
        @Nullable SoldierFaction faction;
        int score;
        private final Set<UUID> soldiers;
        boolean pendingPromotion;

        private Account(Optional<SoldierFaction> faction, int score, Set<UUID> soldiers, boolean pendingPromotion) {
            this.faction = faction.orElse(null);
            this.score = score;
            this.soldiers = new HashSet<>(soldiers);
            this.pendingPromotion = pendingPromotion;
        }

        void setFaction(SoldierFaction faction) {
            if (this.faction != faction) {
                this.faction = faction;
                data.setDirty();
            }
        }

        void setScore(int score) {
            this.score = score;
            data.setDirty();
        }

        void setPendingPromotion(boolean pending) {
            pendingPromotion = pending;
            data.setDirty();
        }

        int size() {
            return soldiers.size();
        }

        void add(UUID soldier) {
            if (soldiers.add(soldier)) {
                data.setDirty();
            }
        }

        void remove(UUID soldier) {
            if (soldiers.remove(soldier)) {
                data.setDirty();
            }
        }
    }
}
