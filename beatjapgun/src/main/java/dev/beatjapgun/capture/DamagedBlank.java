package dev.beatjapgun.capture;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.WeaponBody;
import java.util.function.Consumer;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.component.TooltipDisplay;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.AnvilUpdateEvent;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class DamagedBlank extends Item {
    private static final int XP_COST = 1, REMAINING_PERCENT = 25;
    private final WeaponBody body;

    private DamagedBlank(Properties properties, WeaponBody body) {
        super(properties.stacksTo(1));
        this.body = body;
    }

    public static void register(DeferredRegister.Items items) {
        for (var body : WeaponBody.values()) {
            if (body.faction.equals("japan"))
                items.registerItem(body.id() + "_damaged_blank", props -> new DamagedBlank(props, body));
        }
        NeoForge.EVENT_BUS.addListener(DamagedBlank::repair);
    }

    private static void repair(AnvilUpdateEvent event) {
        if (!(event.getLeft().getItem() instanceof DamagedBlank blank) || !event.getRight().is(Armory.STEEL_INGOTS)) return;
        var result = new ItemStack(Armory.gun(blank.body));
        result.setDamageValue(result.getMaxDamage() * (100 - REMAINING_PERCENT) / 100);
        event.setOutput(result);
        event.setMaterialCost(1);
        event.setXpCost(XP_COST);
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext context, TooltipDisplay display,
                                Consumer<Component> text, TooltipFlag flag) {
        text.accept(Component.translatable("armory.beatjapgun.damaged_blank_tip", XP_COST, REMAINING_PERCENT)
                .withStyle(ChatFormatting.GRAY));
    }
}
