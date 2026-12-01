package dev.beatjap.recruit;

import dev.beatjap.Beatjap;
import dev.beatjap.soldier.SoldierFaction;
import io.netty.buffer.ByteBuf;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.UUIDUtil;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;

public final class RecruitPackets {
    static final StreamCodec<ByteBuf, SoldierFaction> FACTION_CODEC = ByteBufCodecs.fromCodec(SoldierFaction.CODEC);

    private RecruitPackets() {}

    static void register(RegisterPayloadHandlersEvent event) {
        var packets = event.registrar("1");
        packets.playToClient(ChooseFaction.TYPE, ChooseFaction.CODEC);
        packets.playToServer(SelectFaction.TYPE, SelectFaction.CODEC, (packet, context) -> {
            if (context.player() instanceof ServerPlayer player) {
                Recruitment.chooseFaction(player, packet.token(), packet.faction());
            }
        });
    }

    public record ChooseFaction(UUID token, List<SoldierFaction> factions) implements CustomPacketPayload {
        public static final Type<ChooseFaction> TYPE = new Type<>(Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "recruit_choose_faction"));
        static final StreamCodec<ByteBuf, ChooseFaction> CODEC = StreamCodec.composite(
                UUIDUtil.STREAM_CODEC, ChooseFaction::token,
                FACTION_CODEC.apply(ByteBufCodecs.list(SoldierFaction.values().length)), ChooseFaction::factions, ChooseFaction::new);

        @Override public Type<ChooseFaction> type() { return TYPE; }
    }

    public record SelectFaction(UUID token, SoldierFaction faction) implements CustomPacketPayload {
        static final Type<SelectFaction> TYPE = new Type<>(Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "recruit_select_faction"));
        static final StreamCodec<ByteBuf, SelectFaction> CODEC = StreamCodec.composite(
                UUIDUtil.STREAM_CODEC, SelectFaction::token, FACTION_CODEC, SelectFaction::faction, SelectFaction::new);

        @Override public Type<SelectFaction> type() { return TYPE; }
    }
}
