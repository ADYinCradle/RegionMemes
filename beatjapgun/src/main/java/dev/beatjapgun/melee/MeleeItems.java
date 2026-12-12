package dev.beatjapgun.melee;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.MaterialTier;
import dev.beatjapgun.melee.MeleeConfig.Stats;
import java.util.List;
import java.util.function.Consumer;
import net.minecraft.ChatFormatting;
import net.minecraft.core.HolderSet;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.EquipmentSlotGroup;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ToolMaterial;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.component.AttackRange;
import net.minecraft.world.item.component.ItemAttributeModifiers;
import net.minecraft.world.item.component.Tool;
import net.minecraft.world.item.component.TooltipDisplay;
import net.minecraft.world.item.component.Weapon;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;
import org.jspecify.annotations.Nullable;

public final class MeleeItems {
    public static DeferredItem<OfficerSword> OFFICER_SWORD;
    static DeferredItem<Item> POLICE_BATON;

    private MeleeItems() {}

    public static void register(DeferredRegister.Items items, IEventBus bus, List<DeferredItem<? extends Item>> tab) {
        for (var stats : List.of(MeleeConfig.DADAO, MeleeConfig.TYPE95, MeleeConfig.HUANGPU, MeleeConfig.XUEFENG))
            tab.add(items.registerItem(stats.id(), p -> new MeleeItem(p.sword(ToolMaterial.IRON, 0, 0), stats)));
        tab.add(items.registerItem(MeleeConfig.RED_TASSEL.id(), p -> new MeleeItem(p.spear(ToolMaterial.IRON,
                .95F, .95F, .6F, 2.5F, 11.0F, 6.75F, 5.1F, 11.25F, 4.6F), MeleeConfig.RED_TASSEL)));
        tab.add(items.registerItem(MeleeConfig.BAMBOO.id(), p -> new MeleeItem(p.spear(ToolMaterial.WOOD,
                .65F, .7F, .75F, 5.0F, 14.0F, 10.0F, 5.1F, 15.0F, 4.6F), MeleeConfig.BAMBOO)));
        OFFICER_SWORD = items.registerItem(MeleeConfig.TYPE98.id(), OfficerSword::new);
        tab.add(OFFICER_SWORD);
        tab.add(items.registerItem(MeleeConfig.SHOVEL.id(), p -> new MeleeItem(p.shovel(ToolMaterial.IRON, 0, 0), MeleeConfig.SHOVEL)));
        tab.add(items.registerItem(MeleeConfig.POLE.id(), p -> club(p, MeleeConfig.POLE)));
        tab.add(items.registerItem(MeleeConfig.HOOK.id(), p -> new MeleeItem(p.sword(ToolMaterial.IRON, 0, 0)
                .component(DataComponents.TOOL, new Tool(List.of(Tool.Rule.minesAndDrops(HolderSet.direct(
                        Blocks.VINE.builtInRegistryHolder(), Blocks.COBWEB.builtInRegistryHolder()), 1)), 1, 1, true)), MeleeConfig.HOOK)));
        tab.add(items.registerItem(MeleeConfig.CROWBAR.id(), p -> new MeleeItem(
                p.tool(ToolMaterial.IRON, BlockTags.RAILS, 0, 0, 0), MeleeConfig.CROWBAR)));
        POLICE_BATON = items.registerItem(MeleeConfig.BATON.id(), p -> club(p, MeleeConfig.BATON));
        tab.add(POLICE_BATON);
        OfficerSword.register(bus);
        MeleeUpgradeRecipe.register(bus);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOW, MeleeDrops::onDrops);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, BayonetStrike::onBlock);
    }

    private static Item club(Item.Properties properties, Stats stats) {
        var wood = ToolMaterial.WOOD;
        return new MeleeItem(properties.durability(wood.durability()).repairable(wood.repairItems())
                .enchantable(wood.enchantmentValue()).component(DataComponents.WEAPON, new Weapon(1)), stats);
    }
}

class MeleeItem extends Item {
    private final Stats stats;

    MeleeItem(Properties properties, Stats stats) {
        super(properties.attributes(ItemAttributeModifiers.EMPTY).setNoCombineRepair());
        this.stats = stats;
    }

    @Override
    public ItemAttributeModifiers getDefaultAttributeModifiers(ItemStack stack) {
        var modifiers = ItemAttributeModifiers.builder();
        var slot = EquipmentSlotGroup.MAINHAND;
        var add = AttributeModifier.Operation.ADD_VALUE;
        modifiers.add(Attributes.ATTACK_DAMAGE, new AttributeModifier(BASE_ATTACK_DAMAGE_ID, stats.damage(MaterialTier.of(stack)) - 1, add), slot);
        modifiers.add(Attributes.ATTACK_SPEED, new AttributeModifier(BASE_ATTACK_SPEED_ID, stats.speed() - 4, add), slot);
        double reach = stats.reach() - Player.DEFAULT_ENTITY_INTERACTION_RANGE;
        if (reach != 0) modifiers.add(Attributes.ENTITY_INTERACTION_RANGE, new AttributeModifier(Armory.id("reach"), reach, add), slot);
        if (stats == MeleeConfig.POLE || stats == MeleeConfig.BATON)
            modifiers.add(Attributes.ATTACK_KNOCKBACK, new AttributeModifier(Armory.id("knockback"), MeleeConfig.value(MeleeConfig.KNOCKBACK), add), slot);
        return modifiers.build();
    }

    @Override
    public float getDestroySpeed(ItemStack stack, BlockState state) {
        if (stats == MeleeConfig.HOOK && (state.is(Blocks.VINE) || state.is(Blocks.COBWEB)))
            return (float) MeleeConfig.value(MeleeConfig.HOOK_SPEED);
        if (stats == MeleeConfig.CROWBAR && state.is(BlockTags.RAILS))
            return (float) MeleeConfig.value(MeleeConfig.CROWBAR_SPEED);
        return super.getDestroySpeed(stack, state);
    }

    @Override
    public void inventoryTick(ItemStack stack, ServerLevel level, Entity owner, @Nullable EquipmentSlot slot) {
        if (stats != MeleeConfig.RED_TASSEL && stats != MeleeConfig.BAMBOO) return;
        // Piercing attacks use the stack's range component instead of the player's reach.
        float min = MeleeConfig.SPEAR_MIN.get().floatValue(), max = (float) stats.reach();
        var range = stack.get(DataComponents.ATTACK_RANGE);
        if (range.minReach() != min || range.maxReach() != max)
            stack.set(DataComponents.ATTACK_RANGE, new AttackRange(min, max, min, max + Player.CREATIVE_ENTITY_INTERACTION_RANGE_MODIFIER_VALUE,
                    range.hitboxMargin(), range.mobFactor()));
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext context, TooltipDisplay display, Consumer<Component> text, TooltipFlag flag) {
        var tier = Component.translatable("material_tier.beatjapgun." + MaterialTier.of(stack).getSerializedName());
        text.accept(Component.translatable("armory.beatjapgun.material_tier", tier).withStyle(ChatFormatting.GRAY));
    }
}
