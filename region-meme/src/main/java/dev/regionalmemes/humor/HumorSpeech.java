package dev.regionalmemes.humor;

import dev.regionalmemes.RegionalMemes;
import java.util.Optional;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.npc.villager.Villager;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.attachment.IAttachmentHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;

public final class HumorSpeech {
    private record Speech(Component line, long until) {}
    private static final DeferredRegister<AttachmentType<?>> ATTACHMENTS =
            DeferredRegister.create(NeoForgeRegistries.ATTACHMENT_TYPES, RegionalMemes.MOD_ID);
    private static final java.util.function.Supplier<AttachmentType<Speech>> SPEECH = ATTACHMENTS.register("speech",
            () -> AttachmentType.builder(() -> new Speech(Component.empty(), 0))
                    .sync(StreamCodec.composite(ComponentSerialization.STREAM_CODEC, Speech::line,
                            ByteBufCodecs.VAR_LONG, Speech::until, Speech::new)).build());

    static void register(IEventBus bus) { ATTACHMENTS.register(bus); }

    public static void say(ServerLevel level, Villager villager, String key, int ticks) {
        say(level, villager, Component.translatable(key), ticks);
    }

    static void say(ServerLevel level, Villager villager, Component line, int ticks) {
        ((IAttachmentHolder) villager).setData(SPEECH, new Speech(line, level.getGameTime() + ticks));
        var name = Humor.regionOf(villager).flatMap(id -> Humor.region(level.registryAccess(), id)).map(Region::signature)
                .orElseGet(villager::getDisplayName);
        chat(level, villager, name, line);
    }

    static void playerChat(ServerLevel level, ServerPlayer player, String key) {
        chat(level, player, player.getDisplayName(), Component.translatable(key));
    }

    private static void chat(ServerLevel level, net.minecraft.world.entity.Entity speaker, Component name, Component line) {
        var message = Component.translatable("meme.regional_memes.chat", name, line);
        for (var player : level.players()) {
            if (player.distanceToSqr(speaker) <= 32 * 32) player.sendSystemMessage(message);
        }
    }

    public static Optional<Component> current(Villager villager) {
        return ((IAttachmentHolder) villager).getExistingData(SPEECH)
                .filter(speech -> speech.until > villager.level().getGameTime()).map(Speech::line);
    }

    private HumorSpeech() {}
}
