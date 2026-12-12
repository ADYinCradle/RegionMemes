package dev.tides;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Player;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
import net.neoforged.neoforge.network.PacketDistributor;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;

/** The input packet deliberately carries no target, position, timing, damage or stamina. */
public final class CombatNet {
    private static final Input[] BUTTONS = Input.values();
    private static final Action[] ACTIONS = Action.values();

    private static <T> T readId(FriendlyByteBuf buf, T[] choices) {
        int index = buf.readVarInt();
        if (index < 0 || index >= choices.length) throw new io.netty.handler.codec.DecoderException("Unknown combat action");
        return choices[index];
    }

    private record Command(Input button) implements CustomPacketPayload {
        static final Type<Command> TYPE = new Type<>(Identifier.fromNamespaceAndPath(Tides.MOD_ID, "input"));
        static final StreamCodec<FriendlyByteBuf, Command> CODEC = StreamCodec.of(
                (buf, command) -> buf.writeVarInt(command.button.ordinal()), buf -> new Command(readId(buf, BUTTONS)));
        public Type<Command> type() { return TYPE; }
    }

    private record Sync(int id, Combat.State state) implements CustomPacketPayload {
        static final Type<Sync> TYPE = new Type<>(Identifier.fromNamespaceAndPath(Tides.MOD_ID, "stance"));
        static final StreamCodec<FriendlyByteBuf, Sync> CODEC = StreamCodec.of((buf, msg) -> {
            Combat.State s = msg.state;
            buf.writeVarInt(msg.id);
            buf.writeVarInt(s.action().ordinal());
            buf.writeVarLong(s.start());
            buf.writeByte(s.stamina());
            buf.writeVarLong(s.counterUntil());
            buf.writeFloat(s.yaw());
        }, buf -> new Sync(buf.readVarInt(), new Combat.State(readId(buf, ACTIONS),
                buf.readVarLong(), buf.readUnsignedByte(), buf.readVarLong(), buf.readFloat())));
        public Type<Sync> type() { return TYPE; }
    }

    static void register(RegisterPayloadHandlersEvent event) {
        var registry = event.registrar("1");
        registry.playToServer(Command.TYPE, Command.CODEC, (packet, ctx) -> {
            if (ctx.player() instanceof ServerPlayer p) Combat.input(p, packet.button);
        });
        registry.playToClient(Sync.TYPE, Sync.CODEC, (packet, ctx) -> {
            if (ctx.player().level().getEntity(packet.id) instanceof Player p) Combat.receive(p, packet.state);
        });
    }

    public static void send(Input input) {
        ClientPacketDistributor.sendToServer(new Command(input));
    }

    static void publish(ServerPlayer p, boolean visible) {
        var packet = new Sync(p.getId(), Combat.state(p));
        if (visible) PacketDistributor.sendToPlayersTrackingEntityAndSelf(p, packet);
        else PacketDistributor.sendToPlayer(p, packet);
    }
}
