package dev.beatjapgun.industry;

import com.google.common.collect.ImmutableSet;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import it.unimi.dsi.fastutil.ints.Int2ObjectMaps;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.ai.village.poi.PoiType;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.entity.npc.villager.VillagerProfession;
import net.minecraft.world.item.trading.MerchantOffer;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class Quartermaster {
    private static final String ID = "quartermaster";
    public static final ResourceKey<PoiType> JOB_SITE = ResourceKey.create(Registries.POINT_OF_INTEREST_TYPE, Armory.id(ID));
    public static final ResourceKey<VillagerProfession> PROFESSION = ResourceKey.create(Registries.VILLAGER_PROFESSION, Armory.id(ID));

    private Quartermaster() {}

    public static void register(IEventBus bus) {
        var pois = DeferredRegister.create(Registries.POINT_OF_INTEREST_TYPE, BeatjapGun.MOD_ID);
        var professions = DeferredRegister.create(Registries.VILLAGER_PROFESSION, BeatjapGun.MOD_ID);
        pois.register(ID, () -> new PoiType(ImmutableSet.copyOf(
                Armory.WORKSHOP.get().getStateDefinition().getPossibleStates()), 1, 1));
        professions.register(ID, () -> new VillagerProfession(
                Component.translatable("entity.beatjapgun.villager.quartermaster"),
                poi -> poi.is(JOB_SITE), poi -> poi.is(JOB_SITE), ImmutableSet.of(), ImmutableSet.of(),
                SoundEvents.VILLAGER_WORK_WEAPONSMITH,
                Int2ObjectMaps.singleton(1, ResourceKey.create(Registries.TRADE_SET, Armory.id(ID)))));
        pois.register(bus);
        professions.register(bus);
        NeoForge.EVENT_BUS.addListener(Quartermaster::fixPrices);
    }

    private static void fixPrices(PlayerInteractEvent.EntityInteract event) {
        if (event.getLevel().isClientSide() || !(event.getTarget() instanceof Villager villager)
                || !villager.getVillagerData().profession().is(PROFESSION)) return;
        villager.getOffers().replaceAll(offer -> offer instanceof FixedPriceOffer ? offer : new FixedPriceOffer(offer));
    }

    // Hero of the Village discounts the first slot even with zero reputation_discount.
    private static final class FixedPriceOffer extends MerchantOffer {
        FixedPriceOffer(MerchantOffer offer) {
            super(offer.getItemCostA(), offer.getItemCostB(), offer.getResult(), offer.getUses(),
                    offer.getMaxUses(), offer.getXp(), offer.getPriceMultiplier(), offer.getDemand());
        }

        @Override public void addToSpecialPriceDiff(int delta) {}
    }
}
