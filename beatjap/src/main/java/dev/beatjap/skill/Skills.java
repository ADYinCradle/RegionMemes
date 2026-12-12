package dev.beatjap.skill;

import dev.beatjap.Beatjap;
import dev.beatjap.soldier.SoldierFaction;
import java.util.ArrayList;
import java.util.Map;
import java.util.UUID;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EntityTypes;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.capabilities.EntityCapability;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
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
        bus.addListener(Skills::modifiers);
        SkillMenu.MENUS.register(bus);
        NeoForge.EVENT_BUS.addListener(SkillMenu::interact);
        NeoForge.EVENT_BUS.addListener(Skills::login);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOW, (PlayerEvent.Clone event) -> {
            if (event.getEntity() instanceof ServerPlayer player) SkillAttributes.refresh(player);
        });
        NeoForge.EVENT_BUS.addListener(SkillAttributes::tick);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, SkillAttributes::reduceDamage);
    }

    private static void modifiers(RegisterCapabilitiesEvent event) {
        var capability = EntityCapability.create(Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "skill_modifier"),
                Double.class, String.class);
        event.registerEntity(capability, EntityTypes.PLAYER, (player, key) -> switch (key) {
            case "gun_damage" -> SkillProgress.get(player).gunDamageMultiplier();
            case "reload_time" -> SkillProgress.get(player).reloadTimeMultiplier();
            case "recoil" -> SkillProgress.get(player).recoilMultiplier();
            case "spread" -> SkillProgress.get(player).spreadMultiplier();
            case "suppression_duration" -> SkillProgress.get(player).suppressionDurationMultiplier();
            case "flat_melee" -> (double) SkillProgress.flatMeleeBonus(player);
            default -> null;
        });
        var owner = EntityCapability.createVoid(Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "soldier_owner"), UUID.class);
        for (var faction : SoldierFaction.values())
            event.registerEntity(owner, faction.soldierType(), (soldier, context) -> soldier.getOwnerId());
    }

    private static void login(PlayerEvent.PlayerLoggedInEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            var data = SkillProgress.get(player);
            int capped = Math.min(data.experience(), SkillProgress.required(SkillProgress.LIMIT));
            boolean overspent = data.available() < 0;
            if (overspent || capped != data.experience()) {
                player.setData(PROGRESS, new SkillProgress(capped, overspent ? Map.of() : data.allocation()));
            }
            SkillAttributes.refresh(player);
        }
    }
}
