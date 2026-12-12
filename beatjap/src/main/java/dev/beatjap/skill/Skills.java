package dev.beatjap.skill;

import dev.beatjap.Beatjap;
import java.util.ArrayList;
import java.util.Map;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.common.ModConfigSpec;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;

public final class Skills {
    private static final ModConfigSpec.Builder CONFIG = new ModConfigSpec.Builder();
    static final ModConfigSpec.IntValue COEFFICIENT = CONFIG.comment("Experience for point n = coefficient * n * n.")
            .worldRestart().defineInRange("coefficient", 5, 1, Integer.MAX_VALUE / SkillProgress.sumOfSquares(SkillProgress.LIMIT));
    private static final DeferredRegister<AttachmentType<?>> ATTACHMENTS =
            DeferredRegister.create(NeoForgeRegistries.Keys.ATTACHMENT_TYPES, Beatjap.MOD_ID);
    static final DeferredHolder<AttachmentType<?>, AttachmentType<SkillProgress>> PROGRESS =
            ATTACHMENTS.register("skills", () -> AttachmentType.builder(() -> SkillProgress.EMPTY)
                    .serialize(SkillProgress.CODEC).copyOnDeath()
                    .sync((holder, target) -> holder == target, ByteBufCodecs.fromCodec(SkillProgress.CODEC.codec())).build());
    static final DeferredHolder<AttachmentType<?>, AttachmentType<ArrayList<SkillExperience.Kill>>> RECENT =
            ATTACHMENTS.register("recent_kills", () -> AttachmentType.builder(() -> new ArrayList<SkillExperience.Kill>())
                    .serialize(SkillExperience.Kill.LIST.fieldOf("kills")).copyOnDeath().build());

    private Skills() {}

    public static void register(IEventBus bus, ModContainer container) {
        container.registerConfig(ModConfig.Type.SYNCED, CONFIG.build(), "beatjap-skills-server.toml");
        ATTACHMENTS.register(bus);
        SkillMenu.MENUS.register(bus);
        NeoForge.EVENT_BUS.addListener(SkillMenu::interact);
        NeoForge.EVENT_BUS.addListener(Skills::login);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOW, (PlayerEvent.Clone event) -> {
            if (event.getEntity() instanceof ServerPlayer player) SkillAttributes.refresh(player);
        });
        NeoForge.EVENT_BUS.addListener(SkillAttributes::tick);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, SkillAttributes::reduceDamage);
    }

    private static void login(PlayerEvent.PlayerLoggedInEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            var data = SkillProgress.get(player);
            int capped = Math.min(data.experience(), SkillProgress.required(SkillProgress.LIMIT));
            if (data.available() < 0 || capped != data.experience()) {
                player.setData(PROGRESS, new SkillProgress(capped, data.available() < 0 ? Map.of() : data.allocation()));
            }
            SkillAttributes.refresh(player);
        }
    }
}
