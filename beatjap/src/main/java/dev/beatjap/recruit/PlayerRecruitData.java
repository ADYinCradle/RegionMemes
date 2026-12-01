package dev.beatjap.recruit;

import dev.beatjap.Beatjap;
import dev.beatjap.soldier.SoldierFaction;
import java.util.Optional;
import java.util.UUID;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Player;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;
import org.jspecify.annotations.Nullable;

public final class PlayerRecruitData {
    private static final DeferredRegister<AttachmentType<?>> ATTACHMENTS =
            DeferredRegister.create(NeoForgeRegistries.Keys.ATTACHMENT_TYPES, Beatjap.MOD_ID);
    private static final DeferredHolder<AttachmentType<?>, AttachmentType<Optional<SoldierFaction>>> FACTION =
            ATTACHMENTS.register("player_faction", () -> AttachmentType
                    .builder(Optional::<SoldierFaction>empty)
                    .serialize(SoldierFaction.CODEC.optionalFieldOf("faction"), Optional::isPresent)
                    .copyOnDeath()
                    .sync((holder, target) -> holder == target, ByteBufCodecs.optional(RecruitPackets.FACTION_CODEC))
                    .build());
    static final DeferredHolder<AttachmentType<?>, AttachmentType<Optional<Recruitment.Offer>>> OFFER =
            ATTACHMENTS.register("recruit_offer", () -> AttachmentType.builder(Optional::<Recruitment.Offer>empty).build());

    private PlayerRecruitData() {}

    static void register(IEventBus bus) {
        ATTACHMENTS.register(bus);
    }

    public static @Nullable SoldierFaction faction(Player player) {
        var faction = player.getExistingDataOrNull(FACTION);
        return faction == null ? null : faction.orElse(null);
    }

    public static void setFaction(ServerPlayer player, SoldierFaction faction) {
        RecruitData.get(player.level()).account(player.getUUID()).setFaction(faction);
        player.setData(FACTION, Optional.of(faction));
    }

    public static SoldierFaction ownerFaction(ServerLevel level, UUID owner, SoldierFaction fallback) {
        var account = RecruitData.get(level).find(owner);
        return account == null || account.faction == null ? fallback : account.faction;
    }
}
