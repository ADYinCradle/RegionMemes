package dev.tides;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
import net.neoforged.neoforge.network.PacketDistributor;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;

/** A roll request carries no position, direction or timing supplied by the client. */
public final class CombatNet {
    static final int MAX_WARNING_POINTS = 512;

    private record Command() implements CustomPacketPayload {
        static final Type<Command> TYPE = new Type<>(Identifier.fromNamespaceAndPath(Tides.MOD_ID, "roll"));
        static final Command INSTANCE = new Command();
        static final StreamCodec<FriendlyByteBuf, Command> CODEC = StreamCodec.unit(INSTANCE);
        public Type<Command> type() { return TYPE; }
    }

    private record Sync(int id, Combat.State state) implements CustomPacketPayload {
        static final Type<Sync> TYPE = new Type<>(Identifier.fromNamespaceAndPath(Tides.MOD_ID, "roll_state"));
        static final StreamCodec<FriendlyByteBuf, Sync> CODEC = StreamCodec.of((buf, msg) -> {
            buf.writeVarInt(msg.id);
            buf.writeBoolean(msg.state.action() == Action.DODGE);
            buf.writeVarLong(msg.state.start());
            buf.writeFloat(msg.state.yaw());
        }, buf -> new Sync(buf.readVarInt(), new Combat.State(buf.readBoolean() ? Action.DODGE : Action.IDLE,
                buf.readVarLong(), buf.readFloat())));
        public Type<Sync> type() { return TYPE; }
    }

    /** One immutable snapshot at commitment. Rendering and damage use the same world coordinates. */
    public record Warning(int id, Move move, long start, int hit, Vec3 origin, List<Vec3> points)
            implements CustomPacketPayload {
        private static final Type<Warning> TYPE = new Type<>(Identifier.fromNamespaceAndPath(Tides.MOD_ID, "warning"));
        private static final StreamCodec<FriendlyByteBuf, Warning> CODEC = StreamCodec.of((buf, w) -> {
            buf.writeVarInt(w.id);
            buf.writeVarInt(w.move.ordinal());
            buf.writeVarLong(w.start);
            buf.writeVarInt(w.hit);
            Vec3.STREAM_CODEC.encode(buf, w.origin);
            buf.writeVarInt(w.points.size());
            for (var point : w.points) Vec3.STREAM_CODEC.encode(buf, point);
        }, buf -> {
            int id = buf.readVarInt();
            Move move = Move.read(buf.readVarInt());
            long start = buf.readVarLong();
            int hit = buf.readVarInt();
            var origin = Vec3.STREAM_CODEC.decode(buf);
            int size = buf.readVarInt();
            if (size < 0 || size > MAX_WARNING_POINTS) throw new io.netty.handler.codec.DecoderException("Invalid warning count");
            var points = new ArrayList<Vec3>(size);
            for (int i = 0; i < size; i++) points.add(Vec3.STREAM_CODEC.decode(buf));
            return new Warning(id, move, start, hit, origin, List.copyOf(points));
        });
        public Type<Warning> type() { return TYPE; }
    }

    static void register(RegisterPayloadHandlersEvent event) {
        var registry = event.registrar("4");
        registry.playToClient(Warning.TYPE, Warning.CODEC, (packet, ctx) -> {
            if (ctx.player().level().getEntity(packet.id) instanceof WhaleEmpress boss)
                boss.warning = packet;
        });
        registry.playToServer(Command.TYPE, Command.CODEC, (packet, ctx) -> {
            if (ctx.player() instanceof ServerPlayer p) Combat.input(p, Input.DODGE);
        });
        registry.playToClient(Sync.TYPE, Sync.CODEC, (packet, ctx) -> {
            if (ctx.player().level().getEntity(packet.id) instanceof Player p) Combat.receive(p, packet.state);
        });
    }

    public static void send(Input input) {
        if (input == Input.DODGE) ClientPacketDistributor.sendToServer(Command.INSTANCE);
    }

    static void publish(ServerPlayer p, Combat.State state) {
        PacketDistributor.sendToPlayersTrackingEntityAndSelf(p, new Sync(p.getId(), state));
    }

    static void warn(WhaleEmpress boss, int impact, Vec3 from, List<Vec3> points) {
        if (points.isEmpty()) return;
        var packet = new Warning(boss.getId(), boss.move(), boss.level().getGameTime() - boss.moveAge(),
                impact, from, List.copyOf(points));
        PacketDistributor.sendToPlayersTrackingEntity(boss, packet);
    }
}
