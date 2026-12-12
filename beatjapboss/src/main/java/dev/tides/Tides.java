package dev.tides;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import net.minecraft.ChatFormatting;
import net.minecraft.commands.Commands;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.SpawnEggItem;
import net.minecraft.world.level.Level;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

@Mod(Tides.MOD_ID)
public final class Tides {
    public static final String MOD_ID = "beatjapboss";
    // Keep registry keys, resource paths and player data compatible with the local prototype.
    public static final String NAMESPACE = "deepseek_tides";
    private static final DeferredRegister.Entities ENTITIES = DeferredRegister.createEntities(NAMESPACE);
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(NAMESPACE);
    public static final DeferredHolder<EntityType<?>, EntityType<WhaleEmpress>> BOSS =
            ENTITIES.registerEntityType("whale_empress", WhaleEmpress::new, MobCategory.MONSTER,
                    b -> b.sized(4.6f, 3.5f).eyeHeight(2.4f).clientTrackingRange(12)
                            .updateInterval(1).notInPeaceful().noLootTable());
    public static final DeferredHolder<EntityType<?>, EntityType<DeepseekNpc>> NPC =
            ENTITIES.registerEntityType("deepseek", DeepseekNpc::new, MobCategory.CREATURE,
                    b -> b.sized(.7f, 1.98f).eyeHeight(1.63f).clientTrackingRange(10).fireImmune().noLootTable());
    public static final DeferredItem<Item> RELIC = ITEMS.registerSimpleItem("abyssal_tear",
            p -> p.component(net.minecraft.core.component.DataComponents.ENCHANTMENT_GLINT_OVERRIDE, true));
    public static final DeferredItem<Item> SEAL = ITEMS.registerItem("tide_seal", props -> new Item(props.stacksTo(1)) {
        @Override
        public InteractionResult use(Level level, Player player, InteractionHand hand) {
            if (player instanceof ServerPlayer p) {
                if (p.getCooldowns().isOnCooldown(p.getItemInHand(hand))) return InteractionResult.FAIL;
                if (!(level.dimension() == Arena.DIMENSION ? Arena.leave(p) : Arena.enter(p))) return InteractionResult.FAIL;
                p.getCooldowns().addCooldown(p.getItemInHand(hand), 40);
            }
            return InteractionResult.SUCCESS;
        }
    });
    private static final DeferredItem<SpawnEggItem> EGG = ITEMS.registerItem("whale_empress_spawn_egg",
            SpawnEggItem::new, props -> props.spawnEgg(BOSS.get()));

    public Tides(IEventBus modBus) {
        ENTITIES.register(modBus);
        ITEMS.register(modBus);
        modBus.addListener(CombatNet::register);
        modBus.addListener((EntityAttributeCreationEvent event) -> event.put(BOSS.get(), WhaleEmpress.attributes().build()));
        modBus.addListener((EntityAttributeCreationEvent event) -> event.put(NPC.get(), DeepseekNpc.attributes().build()));
        modBus.addListener((BuildCreativeModeTabContentsEvent event) -> {
            if (event.getTabKey().equals(CreativeModeTabs.SPAWN_EGGS)) event.accept(EGG);
            if (event.getTabKey().equals(CreativeModeTabs.COMBAT)) event.accept(SEAL);
            if (event.getTabKey().equals(CreativeModeTabs.INGREDIENTS)) event.accept(RELIC);
        });
        NeoForge.EVENT_BUS.addListener(Tides::commands);
        NeoForge.EVENT_BUS.addListener(Arena::tick);
        NeoForge.EVENT_BUS.addListener(Tides::tooltip);
    }

    private static void tooltip(ItemTooltipEvent event) {
        if (!event.getItemStack().is(SEAL.get())) return;
        var lines = event.getToolTip();
        lines.add(Component.translatable("tides.seal", Component.keybind("key.use")).withStyle(ChatFormatting.AQUA));
        lines.add(Component.translatable("tides.controls", Component.keybind("key.deepseek_tides.dodge"))
                .withStyle(ChatFormatting.GRAY));
        lines.add(Component.translatable("tides.risk").withStyle(ChatFormatting.GOLD));
    }

    private static void commands(RegisterCommandsEvent event) {
        var root = Commands.literal("tides");
        java.util.function.Predicate<net.minecraft.commands.CommandSourceStack> admin = Commands.hasPermission(Commands.LEVEL_GAMEMASTERS);
        root.then(Commands.literal("return").executes(c -> Arena.leave(c.getSource().getPlayerOrException()) ? 1 : 0));
        root.then(Commands.literal("arena").requires(admin).executes(c -> Arena.enter(c.getSource().getPlayerOrException()) ? 1 : 0));
        root.then(Commands.literal("phase").requires(admin).then(Commands.argument("form", IntegerArgumentType.integer(0, 3))
                .executes(c -> {
                    var source = c.getSource();
                    var target = source.getLevel().getEntities(BOSS.get(), b -> b.isAlive() && b.position().distanceToSqr(source.getPosition()) < 4096)
                            .stream().min(java.util.Comparator.comparingDouble(b -> b.position().distanceToSqr(source.getPosition())));
                    if (target.isEmpty()) {
                        source.sendFailure(Component.translatable("tides.missing"));
                        return 0;
                    }
                    int form = IntegerArgumentType.getInteger(c, "form");
                    target.get().practice(form);
                    source.sendSuccess(() -> Component.translatable("tides.practice", form), false);
                    return 1;
                })));
        event.getDispatcher().register(root);
    }
}
