package dev.beatjapgun.emplaced;

import com.mojang.serialization.Codec;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.emplaced.suppression.Tinnitus;
import java.util.Arrays;
import java.util.stream.Collectors;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class Emplacements {
    private static final DeferredRegister.Entities ENTITIES = DeferredRegister.createEntities(BeatjapGun.MOD_ID);
    private static final DeferredRegister.DataComponents COMPONENTS =
            DeferredRegister.createDataComponents(Registries.DATA_COMPONENT_TYPE, BeatjapGun.MOD_ID);
    public static final DeferredHolder<EntityType<?>, EntityType<EmplacementSeat>> SEAT =
            ENTITIES.registerEntityType("emplacement_seat", EmplacementSeat::new, MobCategory.MISC,
                    b -> b.sized(.1F, .1F).noSummon().noLootTable().clientTrackingRange(8));
    public static final DeferredHolder<DataComponentType<?>, DataComponentType<Integer>> ROUNDS =
            COMPONENTS.registerComponentType("emplaced_rounds", b -> b
                    .persistent(Codec.intRange(0, Integer.MAX_VALUE)).networkSynchronized(ByteBufCodecs.VAR_INT));
    public static DeferredHolder<BlockEntityType<?>, BlockEntityType<EmplacementBlockEntity>> TYPE;

    public record Control(int seatId, boolean reload) implements CustomPacketPayload {
        static final Type<Control> TYPE = new Type<>(Identifier.fromNamespaceAndPath(BeatjapGun.MOD_ID, "emplaced_control"));
        @Override public Type<Control> type() { return TYPE; }
    }

    private static void packets(RegisterPayloadHandlersEvent event) {
        event.registrar("1").optional().playToClient(Tinnitus.TYPE, Tinnitus.CODEC);
        event.registrar("1").optional().playToClient(CannonShake.TYPE, ByteBufCodecs.FLOAT.map(CannonShake::new, CannonShake::degrees));
        event.registrar("1").playToServer(Control.TYPE, StreamCodec.composite(
                ByteBufCodecs.VAR_INT, Control::seatId, ByteBufCodecs.BOOL, Control::reload, Control::new),
                (packet, context) -> EmplacementSeat.control(context.player(), packet));
    }

    public static void register(IEventBus bus, DeferredBlock<?>... blocks) {
        var types = DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, BeatjapGun.MOD_ID);
        TYPE = types.register("emplacement", () -> new BlockEntityType<>(EmplacementBlockEntity::new,
                Arrays.stream(blocks).map(DeferredBlock::get).collect(Collectors.toUnmodifiableSet())));
        types.register(bus);
        ENTITIES.register(bus);
        COMPONENTS.register(bus);
        EmplacementCrew.register(bus);
        bus.addListener(Emplacements::packets);
        NeoForge.EVENT_BUS.addListener(CannonShake::impact);
        NeoForge.EVENT_BUS.addListener(EventPriority.HIGHEST, EmplacementBlast::prepare);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, EmplacementBlast::resolve);
        NeoForge.EVENT_BUS.addListener((PlayerEvent.PlayerLoggedOutEvent event) -> {
            var player = event.getEntity();
            if (player.getVehicle() instanceof EmplacementSeat) player.stopRiding();
            EmplacementCrew.logout(player);
        });
    }
}
