package dev.regionalmemes.humor;

import java.util.Comparator;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.attachment.IAttachmentHolder;
import net.neoforged.neoforge.common.ModConfigSpec;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;
import net.neoforged.neoforge.registries.NewDatapackRegistryEvent;
import dev.regionalmemes.RegionalMemes;

public final class Humor {
    private static final ModConfigSpec.Builder SERVER = new ModConfigSpec.Builder();
    private static final ModConfigSpec.BooleanValue ENABLED = SERVER.define("enabled", true);
    private static final ModConfigSpec.ConfigValue<List<? extends String>> DISABLED = SERVER
            .comment("List of fully qualified meme or decoration IDs to turn off.")
            .defineListAllowEmpty("disabled_ids", List.of(), () -> "regional_memes:r06",
                    value -> value instanceof String id && Identifier.tryParse(id) != null && id.contains(":"));
    private static final ModConfigSpec SERVER_SPEC = SERVER.build();

    private static final ModConfigSpec.Builder CLIENT = new ModConfigSpec.Builder();
    public enum Labels { OFF, MIGRANTS, ALL }
    public static final ModConfigSpec.EnumValue<Labels> LABELS = CLIENT.defineEnum("villager_origins", Labels.MIGRANTS);
    private static final ModConfigSpec CLIENT_SPEC = CLIENT.build();

    private static final DeferredRegister<AttachmentType<?>> ATTACHMENTS =
            DeferredRegister.create(NeoForgeRegistries.ATTACHMENT_TYPES, RegionalMemes.MOD_ID);

    public record Origin(Identifier region, boolean migrant, String role, String rule) {
        public Origin(Identifier region, boolean migrant) { this(region, migrant, "", ""); }

        public Optional<String> visibleRole() {
            return !role.isEmpty() && (rule.isEmpty() || enabled(Identifier.parse(rule))) ? Optional.of(role) : Optional.empty();
        }

        static final com.mojang.serialization.MapCodec<Origin> CODEC =
                com.mojang.serialization.codecs.RecordCodecBuilder.mapCodec(i -> i.group(
                        Identifier.CODEC.fieldOf("region").forGetter(Origin::region),
                        com.mojang.serialization.Codec.BOOL.fieldOf("migrant").forGetter(Origin::migrant),
                        com.mojang.serialization.Codec.STRING.optionalFieldOf("role", "").forGetter(Origin::role),
                        com.mojang.serialization.Codec.STRING.optionalFieldOf("rule", "").forGetter(Origin::rule)
                ).apply(i, Origin::new));
    }

    private static final Identifier UNASSIGNED = id("unassigned");
    private static final java.util.function.Supplier<AttachmentType<Origin>> ORIGIN = ATTACHMENTS.register("origin",
            () -> AttachmentType.builder(() -> new Origin(UNASSIGNED, false)).serialize(Origin.CODEC)
                    .sync(StreamCodec.composite(Identifier.STREAM_CODEC, Origin::region,
                            ByteBufCodecs.BOOL, Origin::migrant, ByteBufCodecs.STRING_UTF8, Origin::role,
                            ByteBufCodecs.STRING_UTF8, Origin::rule, Origin::new)).build());
    private static final java.util.function.Supplier<AttachmentType<CompoundTag>> TRADE_BANS = ATTACHMENTS.register("trade_bans",
            () -> AttachmentType.builder(() -> new CompoundTag()).serialize(CompoundTag.CODEC.fieldOf("bans")).build());
    static final java.util.function.Supplier<AttachmentType<CompoundTag>> MEME_HISTORY = ATTACHMENTS.register("meme_history",
            () -> AttachmentType.builder(() -> new CompoundTag()).serialize(CompoundTag.CODEC.fieldOf("history")).copyOnDeath().build());

    public static Identifier id(String path) { return Identifier.fromNamespaceAndPath(RegionalMemes.MOD_ID, path); }

    public static Optional<Village> villageAt(ServerLevel level, BlockPos pos) {
        var villages = Villages.get(level);
        return villages.at(pos, 0).or(() -> {
            villages.discover(level, pos);
            return villages.at(pos, 0);
        });
    }

    public static Optional<Region> region(HolderLookup.Provider registries, Identifier id) {
        return registries.lookup(Region.KEY).flatMap(registry -> registry.get(net.minecraft.resources.ResourceKey.create(Region.KEY, id)))
                .map(Holder::value);
    }

    static List<Holder.Reference<Region>> regions(HolderLookup.Provider registries) {
        return registries.lookup(Region.KEY).orElseThrow().listElements()
                .sorted(Comparator.comparing(value -> value.key().identifier())).toList();
    }

    public static Optional<Identifier> regionOf(Villager villager) {
        var origin = villager.level() instanceof ServerLevel level ? assignOrigin(level, villager) : origin(villager);
        return origin.map(Origin::region);
    }

    public static Optional<Origin> origin(Villager villager) {
        return ((IAttachmentHolder) villager).getExistingData(ORIGIN).filter(value -> !value.region().equals(UNASSIGNED));
    }

    static void setOrigin(Villager villager, Origin origin) { ((IAttachmentHolder) villager).setData(ORIGIN, origin); }

    static void ban(Villager villager, ServerPlayer player, Identifier rule, long now, int ticks) {
        var holder = (IAttachmentHolder) villager;
        var bans = holder.getExistingData(TRADE_BANS).map(CompoundTag::copy).orElseGet(CompoundTag::new);
        for (var id : bans.keySet().stream().toList()) {
            var players = bans.getCompoundOrEmpty(id);
            players.keySet().stream().filter(key -> players.getLongOr(key, 0) <= now).toList().forEach(players::remove);
            if (players.isEmpty()) bans.remove(id);
        }
        var players = bans.getCompoundOrEmpty(rule.toString());
        if (players.getLongOr(player.getStringUUID(), 0) > now) return;
        players.putLong(player.getStringUUID(), now + ticks);
        bans.put(rule.toString(), players);
        holder.setData(TRADE_BANS, bans);
    }

    static boolean banned(Villager villager, ServerPlayer player, long now) {
        var bans = ((IAttachmentHolder) villager).getExistingDataOrNull(TRADE_BANS);
        if (bans == null) return false;
        for (var key : bans.keySet()) {
            var rule = Identifier.tryParse(key);
            if (rule != null && HumorData.memes.containsKey(rule) && enabled(rule)
                    && bans.getCompoundOrEmpty(key).getLongOr(player.getStringUUID(), 0) > now) return true;
        }
        return false;
    }

    static Optional<Origin> assignOrigin(ServerLevel level, Villager villager) {
        return origin(villager).or(() -> {
            var villages = Villages.get(level);
            var home = villager.getBrain().getMemory(MemoryModuleType.HOME)
                    .filter(pos -> pos.dimension().equals(level.dimension())).flatMap(pos -> villages.at(pos.pos(), 0));
            return home.or(() -> villages.at(villager.blockPosition(), 0)).map(village -> assignOrigin(level, villager, village));
        });
    }

    private static Origin assignOrigin(ServerLevel level, Villager villager, Village village) {
        var random = Villages.random(level, village.id(), villager.getUUID().getMostSignificantBits()
                ^ villager.getUUID().getLeastSignificantBits());
        double roll = random.nextDouble();
        var profession = villager.getVillagerData().profession().unwrapKey().map(key -> key.identifier()).orElse(null);
        for (var region : regions(level.registryAccess())) {
            var id = region.key().identifier();
            if (id.equals(village.region())) continue;
            for (var migrant : region.value().migrants()) {
                if (!migrant.matches(village, profession)) continue;
                roll -= migrant.chance();
                if (roll < 0) {
                    var origin = migrantOrigin(villager, id, migrant);
                    setOrigin(villager, origin);
                    return origin;
                }
                break;
            }
        }
        var origin = new Origin(village.region(), false);
        setOrigin(villager, origin);
        return origin;
    }

    private static Origin migrantOrigin(Villager villager, Identifier id, Region.Migrant migrant) {
        var roles = migrant.roles();
        String role = roles.isEmpty() ? "" : roles.get(Math.floorMod(villager.getUUID().hashCode(), roles.size()));
        return new Origin(id, true, role, migrant.rule().or(migrant::meme).map(Identifier::toString).orElse(""));
    }

    static void refreshMigrantRole(Meme.Context context) {
        var villager = context.speaker();
        origin(villager).filter(value -> value.migrant() && value.role().isEmpty()).ifPresent(origin -> {
            var profession = villager.getVillagerData().profession().unwrapKey().map(key -> key.identifier()).orElse(null);
            region(context.level().registryAccess(), origin.region()).flatMap(definition -> definition.migrants().stream()
                    .filter(migrant -> migrant.matches(context.village(), profession)).findFirst()).ifPresent(migrant -> {
                        if (!migrant.roles().isEmpty()) {
                            ((IAttachmentHolder) villager).setData(ORIGIN, migrantOrigin(villager, origin.region(), migrant));
                        }
                    });
        });
    }

    static boolean enabled() { return !SERVER_SPEC.isLoaded() || ENABLED.get(); }

    static List<? extends String> disabledIds() { return SERVER_SPEC.isLoaded() ? DISABLED.get() : List.of(); }

    static boolean enabled(Identifier id) { return enabled() && !disabledIds().contains(id.toString()); }

    static boolean active(Identifier id) { return HumorData.memes.containsKey(id) && enabled(id); }

    private static void registerRegistry(NewDatapackRegistryEvent event) {
        event.<Region>worldRegistry(builder -> builder.key(Region.KEY).codec(Region.CODEC).networkCodec(Region.CODEC));
    }

    public static void register(IEventBus bus, ModContainer container) {
        ATTACHMENTS.register(bus);
        bus.addListener(Humor::registerRegistry);
        HumorSpeech.register(bus);
        TradeHumor.register();
        TalkingVillagers.register();
        ZhumadianChest.register();
        TianjinIncident.register();
        GuangdongPets.register();
        NanningProject.register(bus);
        HumorTrades.register(bus);
        VillageFog.register(bus);
        WorldHumor.register(bus);
        FeudRules.register();
        FeudSites.register();
        container.registerConfig(ModConfig.Type.SYNCED, SERVER_SPEC, "regional_memes-memes-server.toml");
        container.registerConfig(ModConfig.Type.CLIENT, CLIENT_SPEC, "regional_memes-memes-client.toml");
        NeoForge.EVENT_BUS.addListener(HumorData::reload);
        NeoForge.EVENT_BUS.addListener(MemeEvents::tick);
        NeoForge.EVENT_BUS.addListener(MemeEvents::villagerTick);
        NeoForge.EVENT_BUS.addListener(MemeEvents::spatialTick);
        NeoForge.EVENT_BUS.addListener(MemeEvents::naturalSpawn);
        NeoForge.EVENT_BUS.addListener(MemeEvents::blockBreak);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, MemeEvents::blockPlace);
        NeoForge.EVENT_BUS.addListener(TianjinIncident::hit);
        NeoForge.EVENT_BUS.addListener(NanningProject::interact);
        NeoForge.EVENT_BUS.addListener(MemeEvents::blockInteract);
        NeoForge.EVENT_BUS.addListener(NanningProject::joined);
        NeoForge.EVENT_BUS.addListener(NanningProject::left);
        NeoForge.EVENT_BUS.addListener(NanningProject::respawned);
        NeoForge.EVENT_BUS.addListener(NanningProject::changedDimension);
        NeoForge.EVENT_BUS.addListener(HumorCommands::register);
    }

    private Humor() {}
}
