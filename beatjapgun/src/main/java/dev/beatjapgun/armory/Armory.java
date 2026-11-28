package dev.beatjapgun.armory;

import com.mojang.serialization.Codec;
import dev.beatjapgun.BeatjapGun;
import java.util.EnumMap;
import java.util.Map;
import net.minecraft.ChatFormatting;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.flag.FeatureFlags;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.SoundType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
import net.neoforged.neoforge.registries.*;

public final class Armory {
    // Minecraft stores user key bindings under this text key in options.txt.
    public static final String RELOAD_KEY = "key.beatjap.reload";
    private static final DeferredRegister.DataComponents COMPONENTS =
            DeferredRegister.createDataComponents(Registries.DATA_COMPONENT_TYPE, BeatjapGun.MOD_ID);
    public static final DeferredHolder<DataComponentType<?>,DataComponentType<GunLoadout>> LOADOUT =
            COMPONENTS.registerComponentType("loadout", b -> b.persistent(GunLoadout.CODEC));
    static final DeferredHolder<DataComponentType<?>,DataComponentType<Map<String, String>>> PROTOTYPE_PARTS =
            COMPONENTS.registerComponentType("gun_parts", b -> b.persistent(Codec.unboundedMap(Codec.STRING, Codec.STRING)));
    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(BeatjapGun.MOD_ID);
    private static final DeferredRegister<MenuType<?>> MENUS = DeferredRegister.create(Registries.MENU, BeatjapGun.MOD_ID);
    public static final DeferredBlock<WorkshopBlock> WORKSHOP = BLOCKS.registerBlock("workshop", WorkshopBlock::new,
            p -> p.strength(2.5F).sound(SoundType.WOOD).noOcclusion());
    public static final DeferredHolder<MenuType<?>,MenuType<WorkshopMenu>> MENU = MENUS.register("workshop",
            () -> new MenuType<>(WorkshopMenu::new, FeatureFlags.VANILLA_SET));
    public static DeferredItem<BlockItem> WORKSHOP_ITEM;
    public static DeferredItem<Item> AMMO;
    private static final EnumMap<WeaponBody,DeferredItem<HistoricGun>> GUNS = new EnumMap<>(WeaponBody.class);
    private static final EnumMap<WeaponBody,DeferredItem<Item>> BLANKS = new EnumMap<>(WeaponBody.class);
    private static final EnumMap<WorkshopModule,DeferredItem<Item>> MODULES = new EnumMap<>(WorkshopModule.class);
    public static final TagKey<EntityType<?>> JAPANESE_FACTION = TagKey.create(Registries.ENTITY_TYPE, id("japanese_faction"));
    private Armory() {}

    public static Identifier id(String name) { return Identifier.fromNamespaceAndPath(BeatjapGun.MOD_ID, name); }
    public static HistoricGun gun(WeaponBody body) { return GUNS.get(body).get(); }
    public static Item blank(WeaponBody body) { return BLANKS.get(body).get(); }
    public static Item module(WorkshopModule part) { return MODULES.get(part).get(); }

    public static WeaponBody bodyOf(ItemStack stack) {
        if (stack.isEmpty()) return null;
        if (stack.getItem() instanceof HistoricGun gun) return gun.body;
        for (var body : WeaponBody.values()) if (stack.is(blank(body))) return body;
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
            BLANKS.put(body, items.registerSimpleItem(body.id() + "_blank"));
        }
        for (var part : WorkshopModule.values()) MODULES.put(part, items.registerSimpleItem(part.getSerializedName()));
        AMMO = items.registerSimpleItem("arcade_round");
        WORKSHOP_ITEM = items.registerSimpleBlockItem(WORKSHOP);
        registerSaveAliases(items);
        BLOCKS.register(bus);
        COMPONENTS.register(bus);
        MENUS.register(bus);
        bus.addListener(Armory::addToTabs);
        bus.addListener(Armory::registerPackets);
        NeoForge.EVENT_BUS.addListener(HistoricGun::onPlayerTick);
        NeoForge.EVENT_BUS.addListener(Armory::tooltip);
    }

    private static Identifier oldId(String path) { return Identifier.fromNamespaceAndPath("beatjap", path); }

    private static void registerSaveAliases(DeferredRegister.Items items) {
        // Register the old keys as aliases only. New worlds and resaved stacks use beatjapgun IDs.
        for (var item : items.getEntries()) {
            var key = item.getId();
            if (!key.getPath().equals("buddy_portrait") && !key.getPath().equals("quick_release")
                    && !key.getPath().equals("calibration_screw")) items.addAlias(oldId(key.getPath()), key);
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
            e.accept(AMMO);
        } else if (e.getTabKey().equals(CreativeModeTabs.INGREDIENTS)) {
            BLANKS.values().forEach(e::accept);
            MODULES.values().forEach(e::accept);
        } else if (e.getTabKey().equals(CreativeModeTabs.FUNCTIONAL_BLOCKS)) e.accept(WORKSHOP_ITEM);
    }

    private static void tooltip(ItemTooltipEvent e) {
        var stack = e.getItemStack();
        if (stack.getItem() instanceof HistoricGun gun) {
            var state = GunLoadout.of(stack);
            var text = e.getToolTip();
            text.add(Component.translatable("faction.beatjapgun." + gun.body.faction).withStyle(ChatFormatting.GOLD));
            text.add(Component.translatable("armory.beatjapgun.ammo_count", state.rounds(), state.capacity(gun.body)).withStyle(ChatFormatting.AQUA));
            text.add(Component.translatable(state.has(WorkshopModule.SCOPE) ? "armory.beatjapgun.scoped_controls" : "armory.beatjapgun.controls",
                    Component.keybind(RELOAD_KEY), Component.keybind("key.use"), Component.keybind("key.attack")).withStyle(ChatFormatting.GRAY));
            text.add(Component.translatable("armory.beatjapgun.stats", gun.body.damage, gun.body.interval, java.math.BigDecimal.valueOf(state.range(gun.body)).stripTrailingZeros().toPlainString()).withStyle(ChatFormatting.GRAY));
            for (int slot = 0; slot < gun.body.slotCount; slot++) {
                var mod = state.installed(slot);
                text.add(Component.translatable("armory.beatjapgun.socket_row", slot + 1,
                        mod == null ? Component.translatable("armory.beatjapgun.empty") : mod.title()).withStyle(ChatFormatting.DARK_AQUA));
            }
        } else {
            for (var part : WorkshopModule.values()) if (stack.is(module(part))) e.getToolTip().add(part.description());
        }
    }

    public record ReloadRequest() implements CustomPacketPayload {
        public static final Type<ReloadRequest> TYPE = new Type<>(id("reload"));
        public static final ReloadRequest INSTANCE = new ReloadRequest();
        @Override public Type<ReloadRequest> type() { return TYPE; }
    }

    public record ScopedShot() implements CustomPacketPayload {
        public static final Type<ScopedShot> TYPE = new Type<>(id("scoped_shot"));
        public static final ScopedShot INSTANCE = new ScopedShot();
        @Override public Type<ScopedShot> type() { return TYPE; }
    }

    private static void registerPackets(RegisterPayloadHandlersEvent event) {
        var registrar = event.registrar("2");
        registrar.playToServer(ScopedShot.TYPE, StreamCodec.unit(ScopedShot.INSTANCE),
                (packet, ctx) -> HistoricGun.shootScoped(ctx.player()));
        registrar.playToServer(ReloadRequest.TYPE, StreamCodec.unit(ReloadRequest.INSTANCE), (packet, ctx) -> {
            var player = ctx.player();
            var hand = player.getMainHandItem().getItem() instanceof HistoricGun ? InteractionHand.MAIN_HAND : InteractionHand.OFF_HAND;
            HistoricGun.startReload(player, hand);
        });
    }
}
