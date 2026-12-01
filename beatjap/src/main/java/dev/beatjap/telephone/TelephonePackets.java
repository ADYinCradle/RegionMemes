package dev.beatjap.telephone;

import dev.beatjap.Beatjap;
import io.netty.buffer.ByteBuf;
import java.util.List;
import net.minecraft.core.GlobalPos;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;

public final class TelephonePackets {
    private static final StreamCodec<ByteBuf, String> NAME = ByteBufCodecs.stringUtf8(TelephoneNetwork.MAX_NAME_LENGTH);

    private TelephonePackets() {}

    static void register(RegisterPayloadHandlersEvent event) {
        var packets = event.registrar("2");
        packets.playToClient(OpenList.TYPE, OpenList.CODEC);
        packets.playToClient(OpenName.TYPE, OpenName.CODEC);
        packets.playToServer(SelectTarget.TYPE, SelectTarget.CODEC, (packet, context) -> {
            if (context.player() instanceof ServerPlayer player) {
                TelephoneNetwork.travel(player, packet.source(), packet.target());
            }
        });
        packets.playToServer(SubmitName.TYPE, SubmitName.CODEC, (packet, context) -> {
            if (context.player() instanceof ServerPlayer player) {
                TelephoneNetwork.submitName(player, packet.source(), packet.name());
            }
        });
    }

    private static <T extends CustomPacketPayload> CustomPacketPayload.Type<T> type(String path) {
        return new CustomPacketPayload.Type<>(Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, path));
    }

    public record Destination(GlobalPos address, String name, long distance) {
        static final StreamCodec<ByteBuf, Destination> CODEC = StreamCodec.composite(
                GlobalPos.STREAM_CODEC, Destination::address, NAME, Destination::name,
                ByteBufCodecs.VAR_LONG, Destination::distance, Destination::new);
    }

    public record OpenList(GlobalPos source, List<Destination> destinations, Component record) implements CustomPacketPayload {
        public static final Type<OpenList> TYPE = TelephonePackets.type("telephone_open_list");
        static final StreamCodec<ByteBuf, OpenList> CODEC = StreamCodec.composite(
                GlobalPos.STREAM_CODEC, OpenList::source,
                Destination.CODEC.apply(ByteBufCodecs.list()), OpenList::destinations,
                ComponentSerialization.TRUSTED_CONTEXT_FREE_STREAM_CODEC, OpenList::record, OpenList::new);

        @Override public Type<OpenList> type() { return TYPE; }
    }

    public record OpenName(GlobalPos source, String name) implements CustomPacketPayload {
        public static final Type<OpenName> TYPE = TelephonePackets.type("telephone_open_name");
        static final StreamCodec<ByteBuf, OpenName> CODEC = StreamCodec.composite(
                GlobalPos.STREAM_CODEC, OpenName::source, NAME, OpenName::name, OpenName::new);

        @Override public Type<OpenName> type() { return TYPE; }
    }

    public record SelectTarget(GlobalPos source, GlobalPos target) implements CustomPacketPayload {
        static final Type<SelectTarget> TYPE = TelephonePackets.type("telephone_select_target");
        static final StreamCodec<ByteBuf, SelectTarget> CODEC = StreamCodec.composite(
                GlobalPos.STREAM_CODEC, SelectTarget::source, GlobalPos.STREAM_CODEC, SelectTarget::target, SelectTarget::new);

        @Override public Type<SelectTarget> type() { return TYPE; }
    }

    public record SubmitName(GlobalPos source, String name) implements CustomPacketPayload {
        static final Type<SubmitName> TYPE = TelephonePackets.type("telephone_submit_name");
        static final StreamCodec<ByteBuf, SubmitName> CODEC = StreamCodec.composite(
                GlobalPos.STREAM_CODEC, SubmitName::source, NAME, SubmitName::name, SubmitName::new);

        @Override public Type<SubmitName> type() { return TYPE; }
    }
}
