package dev.beatjapgun.melee;

import com.mojang.serialization.Codec;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.MaterialTier;
import java.util.Locale;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ToolMaterial;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.HitResult;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.ModifyDefaultComponentsEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import org.jspecify.annotations.Nullable;

public final class OfficerSword extends MeleeItem {
    public enum Tassel implements StringRepresentable {
        COMPANY, GENERAL;

        @Override public String getSerializedName() { return name().toLowerCase(Locale.ROOT); }
    }

    private static final Identifier DRAWN = Armory.id(MeleeConfig.TYPE98.id());
    private static final Identifier SHEATHED = Armory.id(MeleeConfig.TYPE98.id() + "_sheathed");
    private static final DeferredRegister.DataComponents COMPONENTS =
            DeferredRegister.createDataComponents(Registries.DATA_COMPONENT_TYPE, BeatjapGun.MOD_ID);
    public static final DeferredHolder<DataComponentType<?>, DataComponentType<Tassel>> TASSEL =
            COMPONENTS.registerComponentType("sword_tassel", builder -> builder.persistent(StringRepresentable.fromEnum(Tassel::values)));
    private static final DeferredHolder<DataComponentType<?>, DataComponentType<Long>> NEXT_REPAIR =
            COMPONENTS.registerComponentType("sword_repair_at", builder -> builder.persistent(Codec.LONG));

    OfficerSword(Properties properties) {
        super(properties.sword(ToolMaterial.DIAMOND, 0, 0), MeleeConfig.TYPE98);
    }

    static void register(IEventBus bus) {
        COMPONENTS.register(bus);
        bus.addListener(OfficerSword::defaults);
    }

    private static void defaults(ModifyDefaultComponentsEvent event) {
        event.modify(MeleeItems.OFFICER_SWORD.get(), (components, context, item) -> components.set(DataComponents.ITEM_MODEL, SHEATHED));
    }

    public static boolean sheathed(ItemStack stack) {
        return SHEATHED.equals(stack.get(DataComponents.ITEM_MODEL));
    }

    public static void toggle(ItemStack stack) {
        stack.set(DataComponents.ITEM_MODEL, sheathed(stack) ? DRAWN : SHEATHED);
    }

    @Override
    public InteractionResult use(Level level, Player player, InteractionHand hand) {
        if (!player.isShiftKeyDown() || getPlayerPOVHitResult(level, player, ClipContext.Fluid.NONE).getType() != HitResult.Type.MISS
                || player.getAttackRangeWith(player.getItemInHand(hand)).getClosesetHit(player, 1, EntitySelector.CAN_BE_PICKED)
                .getType() != HitResult.Type.MISS) return InteractionResult.PASS;
        if (!level.isClientSide()) {
            toggle(player.getItemInHand(hand));
            level.playSound(null, player.blockPosition(), SoundEvents.ARMOR_EQUIP_IRON.value(), SoundSource.PLAYERS, .45F, 1.35F);
        }
        return InteractionResult.SUCCESS;
    }

    @Override
    public boolean onLeftClickEntity(ItemStack stack, Player player, Entity target) {
        if (sheathed(stack)) stack.set(DataComponents.ITEM_MODEL, DRAWN);
        return false;
    }

    @Override
    public void inventoryTick(ItemStack stack, ServerLevel level, Entity owner, @Nullable EquipmentSlot slot) {
        if (MaterialTier.of(stack) != MaterialTier.STAR || !stack.isDamaged()) return;
        long now = level.getGameTime();
        var next = stack.get(NEXT_REPAIR.get());
        if (next != null) {
            if (now < next) return;
            stack.setDamageValue(stack.getDamageValue() - 1);
        }
        stack.set(NEXT_REPAIR.get(), now + MeleeConfig.REPAIR_TICKS.get());
    }
}
