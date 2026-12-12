package dev.beatjapgun.armory;

import com.mojang.serialization.Codec;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.compat.SkillLink;
import dev.beatjapgun.emplaced.EmplacementConfig.Kind;
import dev.beatjapgun.emplaced.EmplacementItem;
import dev.beatjapgun.emplaced.EmplacementPart;
import dev.beatjapgun.emplaced.Emplacements;
import dev.beatjapgun.enchant.GunEnchantConfig;
import dev.beatjapgun.enchant.GunEnchantment;
import dev.beatjapgun.industry.GunTierEffects;
import dev.beatjapgun.industry.MaterialTier;
import dev.beatjapgun.melee.MeleeItems;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;
import net.minecraft.ChatFormatting;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.registries.Registries;
import net.minecraft.locale.Language;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.TagKey;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.flag.FeatureFlags;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.phys.shapes.Shapes;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.event.entity.player.AttackEntityEvent;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.network.PacketDistributor;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
import net.neoforged.neoforge.registries.*;

public final class Armory {
    // Minecraft stores user key bindings under this text key in options.txt.
    public static final String RELOAD_KEY = "key.beatjap.reload";
    public static final String MELEE_KEY = "key.beatjapgun.melee";
    private static final DeferredRegister.DataComponents COMPONENTS =
            DeferredRegister.createDataComponents(Registries.DATA_COMPONENT_TYPE, BeatjapGun.MOD_ID);
    public static final DeferredHolder<DataComponentType<?>,DataComponentType<GunLoadout>> LOADOUT =
            COMPONENTS.registerComponentType("loadout", b -> b.persistent(GunLoadout.CODEC));
    static final DeferredHolder<DataComponentType<?>,DataComponentType<Map<String, String>>> PROTOTYPE_PARTS =
            COMPONENTS.registerComponentType("gun_parts", b -> b.persistent(Codec.unboundedMap(Codec.STRING, Codec.STRING)));
    public static final DeferredHolder<DataComponentType<?>,DataComponentType<MaterialTier>> MATERIAL_TIER =
            COMPONENTS.registerComponentType("material_tier", b -> b.persistent(MaterialTier.CODEC));
    public static final DeferredHolder<DataComponentType<?>,DataComponentType<String>> BLUEPRINT_GUN =
            COMPONENTS.registerComponentType("blueprint_gun", b -> b.persistent(Codec.STRING));
    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(BeatjapGun.MOD_ID);
    private static final DeferredRegister<MenuType<?>> MENUS = DeferredRegister.create(Registries.MENU, BeatjapGun.MOD_ID);
    public static final DeferredBlock<WorkshopBlock> WORKSHOP = BLOCKS.registerBlock("workshop", WorkshopBlock::new,
            p -> p.strength(2.5F).sound(SoundType.WOOD).noOcclusion());
    private static final DeferredBlock<?>[] EMPLACEMENTS = Arrays.stream(Kind.values())
            .map(Armory::heavyWeapon).toArray(DeferredBlock<?>[]::new);
    public static final DeferredBlock<EmplacementPart> EMPLACEMENT_PART = BLOCKS.registerBlock("emplacement_part",
            EmplacementPart::new, p -> p.strength(4.0F).sound(SoundType.METAL).noCollision().noLootTable().noTerrainParticles()
                    .pushReaction(PushReaction.IMMOVEABLE));
    public static final DeferredHolder<MenuType<?>,MenuType<WorkshopMenu>> MENU = MENUS.register("workshop",
            () -> new MenuType<>(WorkshopMenu::new, FeatureFlags.VANILLA_SET));
    public static DeferredItem<BlockItem> WORKSHOP_ITEM;
    public static DeferredItem<Item> LEGACY_ROUND, RIFLE_AMMO, PISTOL_AMMO;
    public static DeferredItem<Item> STEEL_INGOT, BRASS_INGOT, GUN_BARREL, GUN_RECEIVER, GUN_STOCK,
            CARTRIDGE_CASE, GUN_BLUEPRINT, ORDNANCE_UPGRADE_TEMPLATE;
    private static final EnumMap<WeaponBody,DeferredItem<HistoricGun>> GUNS = new EnumMap<>(WeaponBody.class);
    private static final EnumMap<WeaponBody,DeferredItem<Item>> BLANKS = new EnumMap<>(WeaponBody.class);
    private static final EnumMap<WorkshopModule,DeferredItem<Item>> MODULES = new EnumMap<>(WorkshopModule.class);
    private static final List<DeferredItem<? extends Item>> COMBAT_ITEMS = new ArrayList<>();
    private static final List<DeferredItem<Item>> RELOAD_ITEMS = new ArrayList<>();
    private static final TagKey<Item> RIFLE_GROUP = TagKey.create(Registries.ITEM, id("ammo/rifle"));
    private static final TagKey<Item> PISTOL_GROUP = TagKey.create(Registries.ITEM, id("ammo/pistol"));
    public static final TagKey<EntityType<?>> JAPANESE_FACTION = TagKey.create(Registries.ENTITY_TYPE, id("japanese_faction"));
    public static final TagKey<Item> USES_RIFLE_AMMO = TagKey.create(Registries.ITEM, id("uses_rifle_ammo"));
    public static final TagKey<Item> USES_PISTOL_AMMO = TagKey.create(Registries.ITEM, id("uses_pistol_ammo"));
    public static final TagKey<Item> STEEL_INGOTS = TagKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath("c", "ingots/steel"));
    public static final TagKey<Item> BRASS_INGOTS = TagKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath("c", "ingots/brass"));
    public static final TagKey<Item> UPGRADEABLE_GUNS = TagKey.create(Registries.ITEM, id("upgradeable_guns"));
    public static final TagKey<Item> FITTINGS = TagKey.create(Registries.ITEM, id("fittings"));
    private Armory() {}

    public static Identifier id(String name) { return Identifier.fromNamespaceAndPath(BeatjapGun.MOD_ID, name); }
    public static HistoricGun gun(WeaponBody body) { return GUNS.get(body).get(); }
    public static Item blank(WeaponBody body) {
        var blank = BLANKS.get(body);
        return blank == null ? null : blank.get();
    }
    public static Item module(WorkshopModule part) { return MODULES.get(part).get(); }

    public static Item ammoFor(ItemStack gun) {
        if (gun.is(USES_RIFLE_AMMO)) return RIFLE_AMMO.get();
        if (gun.is(USES_PISTOL_AMMO)) return PISTOL_AMMO.get();
        return switch (((HistoricGun) gun.getItem()).body.type) {
            case BOLT_ACTION_RIFLE, LIGHT_MACHINE_GUN -> RIFLE_AMMO.get();
            case PISTOL, SUBMACHINE_GUN -> PISTOL_AMMO.get();
        };
    }

    public static boolean hasReserve(Player player, ItemStack gun) {
        return player.hasInfiniteMaterials() || player.getInventory().countItem(LEGACY_ROUND.get()) > 0
                || player.getInventory().countItem(ammoFor(gun)) > 0;
    }

    static double carriedReloadMultiplier(Player player, Item ammo) {
        var group = ammo == RIFLE_AMMO.get() ? RIFLE_GROUP : PISTOL_GROUP;
        boolean carried = matchesReloadItem(player.getOffhandItem(), group)
                || player.getInventory().getNonEquipmentItems().stream().anyMatch(stack -> matchesReloadItem(stack, group));
        return carried ? .65 : 1;
    }

    private static boolean matchesReloadItem(ItemStack stack, TagKey<Item> group) {
        return stack.is(group) && RELOAD_ITEMS.stream().anyMatch(item -> stack.is(item.get()));
    }

    private static DeferredBlock<HeavyWeaponBlock> heavyWeapon(Kind kind) {
        var shape = switch (kind) {
            case MAXIM_TYPE24, TYPE92_HMG -> Shapes.or(Block.box(1, 0, 0, 15, 11, 13),
                    Block.box(5, 11, 0, 11, kind == Kind.MAXIM_TYPE24 ? 19 : 18, 16));
            case MORTAR_82 -> Shapes.or(Block.box(3, 0, 4, 13, 3, 16), Block.box(5, 3, 0, 11, 16, 14));
            case TYPE89_DISCHARGER -> Block.box(4, 0, 3, 12, 13, 13);
            case BARREL_PROJECTOR -> Block.box(5, 0, 5, 16, 16, 16);
            default -> Block.box(0, 0, 0, 16, 14, 16);
        };
        return BLOCKS.registerBlock(kind.id(), p -> new HeavyWeaponBlock(p, kind, shape),
                p -> p.strength(kind == Kind.MORTAR_82 ? 3.5F : 4.0F).sound(SoundType.METAL).noOcclusion());
    }

    public static WeaponBody bodyOf(ItemStack stack) {
        if (stack.isEmpty()) return null;
        if (stack.getItem() instanceof HistoricGun gun) return gun.body;
        for (var entry : BLANKS.entrySet()) if (stack.is(entry.getValue().get())) return entry.getKey();
        return null;
    }

    public static WorkshopModule moduleOf(ItemStack stack) {
        if (!stack.isEmpty()) {
            for (var part : WorkshopModule.values()) if (stack.is(module(part))) return part;
        }
        return null;
    }

    public static void register(DeferredRegister.Items items, IEventBus bus) {
        for (var body : WeaponBody.values()) {
            GUNS.put(body, items.registerItem(body.id(), props -> new HistoricGun(props, body)));
            if (!body.faction.equals("japan")) BLANKS.put(body, items.registerSimpleItem(body.id() + "_blank"));
        }
        for (var part : WorkshopModule.values()) MODULES.put(part, items.registerSimpleItem(part.getSerializedName()));
        LEGACY_ROUND = items.registerSimpleItem("arcade_round");
        RIFLE_AMMO = items.registerSimpleItem("rifle_ammo");
        PISTOL_AMMO = items.registerSimpleItem("pistol_ammo");
        WORKSHOP_ITEM = items.registerSimpleBlockItem(WORKSHOP);
        registerEquipment(items, bus);
        registerIndustryItems(items);
        registerSaveAliases(items);
        BLOCKS.register(bus);
        Emplacements.register(bus, EMPLACEMENTS);
        COMPONENTS.register(bus);
        MENUS.register(bus);
        bus.addListener(Armory::addToTabs);
        bus.addListener(Armory::registerPackets);
        NeoForge.EVENT_BUS.addListener(HistoricGun::onPlayerTick);
        NeoForge.EVENT_BUS.addListener(EventPriority.HIGH, GunCombat::armorEffect);
        NeoForge.EVENT_BUS.addListener(GunCombat::helmetWear);
        NeoForge.EVENT_BUS.addListener(Armory::blockAttack);
        NeoForge.EVENT_BUS.addListener(Armory::entityAttack);
        NeoForge.EVENT_BUS.addListener(Armory::tooltip);
    }

    private static void blockAttack(PlayerInteractEvent.LeftClickBlock event) {
        if (event.getAction() != PlayerInteractEvent.LeftClickBlock.Action.ABORT
                && HistoricGun.heldGunHand(event.getEntity()) != null) event.setCanceled(true);
    }

    private static void entityAttack(AttackEntityEvent event) {
        if (HistoricGun.heldGunHand(event.getEntity()) != null) event.setCanceled(true);
    }

    private static void registerEquipment(DeferredRegister.Items items, IEventBus bus) {
        for (String name : List.of("mukden_sealed_rifle", "skyward_rifle")) COMBAT_ITEMS.add(items.registerSimpleItem(name));
        for (String name : List.of("arisaka_5_round_clip", "mauser_5_round_clip", "thompson_50_round_drum", "zb26_magazine"))
            RELOAD_ITEMS.add(items.registerSimpleItem(name));
        COMBAT_ITEMS.addAll(RELOAD_ITEMS);
        for (String name : List.of("mortar_shell_82mm", "type_89_discharger_round",
                "gyokusai_rebate_tanto", "stick_grenade", "type97_grenade", "satchel_charge", "watermelon_mine", "stone_mine",
                "shanxi_vinegar_molotov", "douzhi_gas_bomb", "shell_37mm", "shell_standard", "shell_heavy")) {
            COMBAT_ITEMS.add(items.registerSimpleItem(name));
        }
        MeleeItems.register(items, bus, COMBAT_ITEMS);
        for (var block : EMPLACEMENTS) COMBAT_ITEMS.add(EmplacementItem.register(items, block));
    }

    private static void registerIndustryItems(DeferredRegister.Items items) {
        STEEL_INGOT = items.registerSimpleItem("steel_ingot");
        BRASS_INGOT = items.registerSimpleItem("brass_ingot");
        GUN_BARREL = items.registerSimpleItem("gun_barrel");
        GUN_RECEIVER = items.registerSimpleItem("gun_receiver");
        GUN_STOCK = items.registerSimpleItem("gun_stock");
        CARTRIDGE_CASE = items.registerSimpleItem("cartridge_case");
        GUN_BLUEPRINT = items.registerSimpleItem("gun_blueprint",
                p -> p.component(BLUEPRINT_GUN.get(), WeaponBody.BERGMANN_MP18.id()));
        ORDNANCE_UPGRADE_TEMPLATE = items.registerSimpleItem("ordnance_upgrade_template");
    }

    private static Identifier oldId(String path) { return Identifier.fromNamespaceAndPath("beatjap", path); }

    private static void registerSaveAliases(DeferredRegister.Items items) {
        // Only items shipped under beatjap need save aliases.
        for (var body : List.of(WeaponBody.C96, WeaponBody.BAYI_CARBINE, WeaponBody.TYPE_38, WeaponBody.TYPE_100)) {
            items.addAlias(oldId(body.id()), GUNS.get(body).getId());
        }
        for (var body : List.of(WeaponBody.C96, WeaponBody.BAYI_CARBINE)) {
            items.addAlias(oldId(body.id() + "_blank"), BLANKS.get(body).getId());
        }
        for (var body : WeaponBody.values()) {
            if (!body.faction.equals("japan")) continue;
            var replacement = switch (body.type) {
                case BOLT_ACTION_RIFLE -> WeaponBody.ZHONGZHENG_RIFLE;
                case SUBMACHINE_GUN -> WeaponBody.BERGMANN_MP18;
                case PISTOL -> WeaponBody.C96;
                case LIGHT_MACHINE_GUN -> WeaponBody.CZECH_ZB26;
            };
            var target = BLANKS.get(replacement).getId();
            items.addAlias(id(body.id() + "_blank"), target);
            if (body == WeaponBody.TYPE_38 || body == WeaponBody.TYPE_100)
                items.addAlias(oldId(body.id() + "_blank"), target);
        }
        items.addAlias(oldId("arcade_round"), LEGACY_ROUND.getId());
        for (String name : List.of("ammo_792x57_mauser", "ammo_65x50_arisaka"))
            items.addAlias(id(name), RIFLE_AMMO.getId());
        for (String name : List.of("ammo_763_mauser", "ammo_8x22_nambu", "ammo_45_acp"))
            items.addAlias(id(name), PISTOL_AMMO.getId());
        for (var item : List.of(WORKSHOP_ITEM, MODULES.get(WorkshopModule.SCOPE),
                MODULES.get(WorkshopModule.EXTENDED_MAGAZINE))) {
            items.addAlias(oldId(item.getId().getPath()), item.getId());
        }
        Map.of("ember_rune", "blaze_powder", "venom_rune", "spider_eye", "echo_seal", "glow_ink_sac")
                .forEach((removed, material) -> {
                    items.addAlias(id(removed), Identifier.withDefaultNamespace(material));
                    items.addAlias(oldId(removed), Identifier.withDefaultNamespace(material));
                });
        BLOCKS.addAlias(oldId("workshop"), WORKSHOP.getId());
        MENUS.addAlias(oldId("workshop"), MENU.getId());
        COMPONENTS.addAlias(oldId("loadout"), LOADOUT.getId());
        COMPONENTS.addAlias(oldId("gun_parts"), PROTOTYPE_PARTS.getId());

        items.addAlias(oldId("pistol"), GUNS.get(WeaponBody.C96).getId());
        items.addAlias(oldId("rifle"), GUNS.get(WeaponBody.TYPE_38).getId());
        for (String metal : new String[]{"copper", "iron", "gold"}) {
            for (String shape : new String[]{"short_frame", "long_frame", "grip", "core"}) {
                items.addAlias(oldId(metal + "_" + shape), Identifier.withDefaultNamespace(metal + "_ingot"));
            }
        }
    }

    private static void addToTabs(BuildCreativeModeTabContentsEvent e) {
        if (e.getTabKey().equals(CreativeModeTabs.COMBAT)) {
            GUNS.values().forEach(e::accept);
            e.accept(RIFLE_AMMO);
            e.accept(PISTOL_AMMO);
            COMBAT_ITEMS.forEach(e::accept);
        } else if (e.getTabKey().equals(CreativeModeTabs.INGREDIENTS)) {
            BLANKS.values().forEach(e::accept);
            MODULES.values().forEach(e::accept);
            List.of(STEEL_INGOT, BRASS_INGOT, GUN_BARREL, GUN_RECEIVER, GUN_STOCK, CARTRIDGE_CASE,
                    GUN_BLUEPRINT, ORDNANCE_UPGRADE_TEMPLATE).forEach(e::accept);
        } else if (e.getTabKey().equals(CreativeModeTabs.FUNCTIONAL_BLOCKS)) e.accept(WORKSHOP_ITEM);
    }

    private static void tooltip(ItemTooltipEvent e) {
        var stack = e.getItemStack();
        if (stack.getItem() instanceof HistoricGun gun) {
            var state = GunLoadout.of(stack);
            var text = e.getToolTip();
            text.add(Component.translatable("faction.beatjapgun." + gun.body.faction).withStyle(ChatFormatting.GOLD));
            text.add(Component.translatable("armory.beatjapgun.ammo_count", state.rounds(), state.capacity(gun.body, stack)).withStyle(ChatFormatting.AQUA));
            text.add(Component.translatable("armory.beatjapgun.ammo_type", ammoFor(stack).getDefaultInstance().getHoverName())
                    .withStyle(ChatFormatting.GRAY));
            text.add(Component.translatable("armory.beatjapgun.controls", Component.keybind("key.attack"),
                    Component.keybind("key.use"), Component.keybind(RELOAD_KEY), Component.keybind(MELEE_KEY)).withStyle(ChatFormatting.GRAY));
            var tier = MaterialTier.of(stack);
            text.add(Component.translatable("armory.beatjapgun.stats",
                    displayNumber(GunTierEffects.bodyDamage(gun.body, tier, 0)), gun.body.interval,
                    stat(state.range(gun.body, stack))).withStyle(ChatFormatting.GRAY));
            text.add(Component.translatable("armory.beatjapgun.reload_ticks", state.reloadTicks(gun.body, stack, e.getEntity()))
                    .withStyle(ChatFormatting.GRAY));
            if (e.getEntity() != null) SkillLink.tooltip(e.getEntity(), text);
            double steady = GunEnchantConfig.steadyDamage(stack);
            double handling = GunEnchantConfig.steadyMultiplier(stack);
            if (steady > 0 || handling < 1)
                text.add(Component.translatable("armory.beatjapgun.aim_stats", stat(GunTierEffects.bodyDamage(gun.body, tier, steady)),
                        stat(100 * (1 - handling))).withStyle(ChatFormatting.GRAY));
            double distant = GunEnchantConfig.longShotDamage(stack);
            if (distant > 0)
                text.add(Component.translatable("armory.beatjapgun.distance_stats", stat(GunEnchantConfig.longShotDistance()),
                        stat(GunTierEffects.bodyDamage(gun.body, tier, distant))).withStyle(ChatFormatting.GRAY));
            double chance = GunEnchantConfig.saveChance(stack);
            if (chance > 0)
                text.add(Component.translatable("armory.beatjapgun.save_chance", stat(chance * 100)).withStyle(ChatFormatting.GRAY));
            if (GunEnchantment.SUPPRESSED.level(stack) > 0)
                text.add(Component.translatable("armory.beatjapgun.shot_volume", stat(GunEnchantConfig.suppressedVolume()))
                        .withStyle(ChatFormatting.GRAY));
            for (int slot = 0; slot < gun.body.slotCount; slot++) {
                var mod = state.installed(slot);
                text.add(Component.translatable("armory.beatjapgun.socket_row", slot + 1,
                        mod == null ? Component.translatable("armory.beatjapgun.empty") : mod.title()).withStyle(ChatFormatting.DARK_AQUA));
            }
        } else if (stack.is(Items.GOLD_BLOCK)) {
            e.getToolTip().add(Component.translatable("armory.beatjapgun.gold_block_tip").withStyle(ChatFormatting.GRAY));
        } else {
            var part = moduleOf(stack);
            if (part != null) part.describe(MaterialTier.of(stack), e.getToolTip());
        }
        var item = stack.getItem();
        if (item.builtInRegistryHolder().key().identifier().getNamespace().equals(BeatjapGun.MOD_ID)) {
            String key = item.getDescriptionId() + ".tooltip";
            if (Language.getInstance().has(key)) e.getToolTip().add(Component.translatable(key).withStyle(ChatFormatting.GRAY));
        }
    }

    private static String stat(double value) { return displayNumber(Math.round(value * 1000) / 1000.0); }

    static String displayNumber(double value) {
        return java.math.BigDecimal.valueOf(value).stripTrailingZeros().toPlainString();
    }

    public record ReloadRequest() implements CustomPacketPayload {
        public static final Type<ReloadRequest> TYPE = new Type<>(id("reload"));
        public static final ReloadRequest INSTANCE = new ReloadRequest();
        @Override public Type<ReloadRequest> type() { return TYPE; }
    }

    public record FireRequest(int slot, float pitch, float yaw, boolean stoppedSprint) implements CustomPacketPayload {
        public static final Type<FireRequest> TYPE = new Type<>(id("fire"));
        private static final StreamCodec<RegistryFriendlyByteBuf, FireRequest> CODEC = StreamCodec.composite(
                ByteBufCodecs.VAR_INT, FireRequest::slot, ByteBufCodecs.FLOAT, FireRequest::pitch,
                ByteBufCodecs.FLOAT, FireRequest::yaw, ByteBufCodecs.BOOL, FireRequest::stoppedSprint, FireRequest::new);
        @Override public Type<FireRequest> type() { return TYPE; }
    }

    public record MeleeRequest() implements CustomPacketPayload {
        public static final Type<MeleeRequest> TYPE = new Type<>(id("melee"));
        public static final MeleeRequest INSTANCE = new MeleeRequest();
        @Override public Type<MeleeRequest> type() { return TYPE; }
    }

    public record ShotRecoil(float pitch, float yawLimit) implements CustomPacketPayload {
        public static final Type<ShotRecoil> TYPE = new Type<>(id("shot_recoil"));
        private static final StreamCodec<RegistryFriendlyByteBuf, ShotRecoil> CODEC = StreamCodec.composite(
                ByteBufCodecs.FLOAT, ShotRecoil::pitch, ByteBufCodecs.FLOAT, ShotRecoil::yawLimit, ShotRecoil::new);
        @Override public Type<ShotRecoil> type() { return TYPE; }
    }

    private static void registerPackets(RegisterPayloadHandlersEvent event) {
        var registrar = event.registrar("3");
        registrar.playToServer(FireRequest.TYPE, FireRequest.CODEC, (packet, ctx) -> {
            if (!(ctx.player() instanceof ServerPlayer player)) return;
            var hand = HistoricGun.heldGunHand(player);
            if (hand == null || packet.slot() != (hand == InteractionHand.MAIN_HAND
                    ? player.getInventory().getSelectedSlot() : -1)) return;
            var stack = player.getItemInHand(hand);
            if (!(stack.getItem() instanceof HistoricGun gun)) return;
            var tier = MaterialTier.of(stack);
            float scale = HistoricGun.recoilMultiplier(player, stack);
            if (HistoricGun.shoot(player, packet.pitch(), packet.yaw(), packet.stoppedSprint())) {
                var kick = GunCombat.recoil(gun.body, tier);
                PacketDistributor.sendToPlayer(player, new ShotRecoil(kick.pitch() * scale, kick.yawLimit() * scale));
            }
        });
        registrar.playToClient(ShotRecoil.TYPE, ShotRecoil.CODEC);
        registrar.playToServer(MeleeRequest.TYPE, StreamCodec.unit(MeleeRequest.INSTANCE),
                (packet, ctx) -> HistoricGun.melee(ctx.player()));
        registrar.playToServer(ReloadRequest.TYPE, StreamCodec.unit(ReloadRequest.INSTANCE), (packet, ctx) -> {
            var player = ctx.player();
            var hand = HistoricGun.heldGunHand(player);
            if (hand != null) HistoricGun.startReload(player, hand);
        });
    }
}
