package dev.regionalmemes.guangdong;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.regionalmemes.RegionalMemes;
import net.minecraft.core.Holder;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.consume_effects.ConsumeEffect;
import net.minecraft.world.level.Level;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;

public record DishBonus(Holder<Attribute> attribute, double amount) implements ConsumeEffect {
    private static final String PREFIX = "dish/";
    private static final MapCodec<DishBonus> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            Attribute.CODEC.fieldOf("attribute").forGetter(DishBonus::attribute),
            Codec.DOUBLE.fieldOf("amount").forGetter(DishBonus::amount)
    ).apply(instance, DishBonus::new));
    static final Type<DishBonus> TYPE = new Type<>(CODEC, StreamCodec.composite(
            Attribute.STREAM_CODEC, DishBonus::attribute, ByteBufCodecs.DOUBLE, DishBonus::amount, DishBonus::new));

    @Override
    public Type<DishBonus> getType() {
        return GuangdongCooking.DISH_BONUS.get();
    }

    @Override
    public boolean apply(Level level, ItemStack stack, LivingEntity eater) {
        if (!(level instanceof ServerLevel) || !(eater instanceof Player player)) {
            return false;
        }
        Identifier food = BuiltInRegistries.ITEM.getKey(stack.getItem());
        Identifier id = GuangdongCooking.id(PREFIX + food.getNamespace() + "/" + food.getPath());
        var target = player.getAttribute(attribute);
        if (target == null || target.hasModifier(id)) {
            return false;
        }
        target.addPermanentModifier(new AttributeModifier(id, amount, AttributeModifier.Operation.ADD_VALUE));
        player.sendOverlayMessage(Component.translatable("message.regional_memes.first_taste", stack.getHoverName()));
        return true;
    }

    static void onPlayerClone(PlayerEvent.Clone event) {
        if (!event.isWasDeath()) {
            return;
        }
        var player = event.getEntity();
        float previousMaxHealth = player.getMaxHealth();
        // Vanilla saves permanent modifiers on logout but only copies base attributes on death.
        for (var packed : event.getOriginal().getAttributes().pack()) {
            for (var modifier : packed.modifiers()) {
                var id = modifier.id();
                if (id.getNamespace().equals(RegionalMemes.MOD_ID) && id.getPath().startsWith(PREFIX)) {
                    var target = player.getAttribute(packed.attribute());
                    if (target != null) {
                        target.addOrReplacePermanentModifier(modifier);
                    }
                }
            }
        }
        if (player.getHealth() == previousMaxHealth && player.getMaxHealth() != previousMaxHealth) {
            player.setHealth(player.getMaxHealth());
        }
    }
}
