from pipeline.validate import validate_article


title = "Five killed and foreign hostages seized in militant attack on Pakistan minee"

summary = """
Militants from the Balochistan Liberation Front (BLF) attacked the Reko Diq copper and gold mining project in Pakistan’s Balochistan province, killing five people and taking 46 hostages, including two Australian and two South African nationals. Fourteen others were wounded in the assault, which the BLF said began with explosives used to breach an entrance gate. Balochistan Chief Minister Sarfaz Bugti confirmed four civilians and one security staff member died during the attack and ensuing firefight, adding that security forces had since safely secured more than 950 people, including foreign nationals, at the site. The mine is operated by Barrick Mining Corporation, which co-owns the project with the Pakistani government and said staff safety was its “utmost priority.” Australian Foreign Minister Penny Wong confirmed at least two citizens were among those seized and expressed “serious concerns” for their welfare, while the South African High Commission in Islamabad verified at least two South Africans were taken hostage. The BLF released footage purporting to show the captives. Local officials initially attributed the raid to the Balochistan Liberation Army (BLA), the region’s largest armed separatist group, which is designated a terrorist organization by Pakistan, the UK, and the US. The BLF and BLA frequently coordinate attacks, according to the Mapping Militants Project, though no such coordination has been indicated for this incident. Reko Diq lies roughly 500 kilometres west of Quetta near the Iranian and Afghan borders, an area long prone to separatist violence targeting infrastructure and security forces. The UK Foreign Office advises against all travel to Balochistan.
"""

source_content = """

Share article


Print article

Eight people were killed, including one Australian and two South Africans, and dozens more people were taken hostage by militants who attacked a gold and copper mine in the restive Balochistan province of Pakistan over the weekend.

The Australian government said Sunday that “other Australians affected by the attack are now safe”. At least one other Australian had been taken hostage, the government said.

The Balochistan Liberation Front (BLF), a militant group fighting for independence for the southwestern region of the country, has claimed responsibility.

The targeting of foreign nationals and major infrastructure projects in Balochistan is not a new phenomenon. However, the latest attack signals a further expansion in the long-running insurgency by separatist militant groups in the region.

Previously, Chinese nationals working on projects associated with a major infrastructure undertaking known as the China–Pakistan Economic Corridor were among the principal targets of militant attacks.

The latest incident, involving Australian and South African nationals, introduces a new international dimension to this longstanding conflict. The foreigners were working for the Reko Diq copper and goldmine, operated by the Barrick Mining Corporation, based in Canada.

Understand how AI is changing society, with our weekly newsletter
Please enter your email...


Subscribe for free
So, who is the group behind this weekend’s attack and why are they at war with the Pakistani military?

A long-running insurgency
Comprising about 44% of Pakistan’s total land mass, Balochistan is a vast, arid frontier of rugged mountains and desert. Yet, beneath its barren surface lies some of the world’s largest reserves of natural gas, copper, gold and coal.

Despite this mineral wealth, decades of political and economic marginalisation and oppressive militarisation have left the province dramatically underdeveloped. There are very few formal employment opportunities. The poverty rate hovers around 70%.

Musa Farman/EPA
A woman stands next to the rubble of her destroyed home in Awaran, Balochistan province, following a powerful earthquake in September 2013.
With few legitimate opportunities to earn a living, millions of Baloch people depend on informal cross-border trade for their livelihoods. Some smuggle fuel and household goods from neighbouring Iran along the southern border, while others trade consumer goods and food across the Afghanistan border to the north.

This is partly what has driven separatist militant organisations such as the BLF and others to violence – longstanding grievances over the extraction of natural resources and the limited economic benefits this brings to local communities.

However, this is not the only source of discontent. Students, political activists, journalists and human rights defenders in Balochistan have long been subjected to enforced disappearances, allegedly at the hands of state officials or others acting on their behalf.

Amnesty International says more than 10,000 cases of alleged enforced disappearances have been recorded nationwide by Pakistan’s Commission of Inquiry since 2011, including some 2,700 from Balochistan. Baloch activists maintain the actual number in their region is considerably higher, running into the tens of thousands.

Because many victims are never heard from again, the relatives of victims sometimes find solace when a body is discovered. As one researcher put it, “a corpse can become mercy.”

However, instead of engaging directly with these grievances through political dialogue, the state has increasingly relied on military action to suppress dissent. And those advocating a political solution to the conflict have themselves faced intimidation, arrest and prosecution.

This includes Mahrang Baloch, who has advocated on behalf of the families of the disappeared, and human rights lawyer Imaan Mazari and her husband, Hadi Ali Chattha. They, along with others, have faced serious criminal charges that human rights advocates have described as fabricated and politically motivated.

Mazari and Chattha were each sentenced in October to 10 years in prison for an alleged security breach, months after being sentenced to 17 years for various other offences. Baloch was sentenced in June to life in prison in the death of a paramilitary soldier.


Supporters of Mahrang Baloch rally in 2025 to demand her release from prison. Shahzaib Akber/EPA
Geopolitical dimensions
The recent attack cannot be viewed in isolation from the wider geopolitical contest surrounding Balochistan. Its proximity to both Afghanistan and Iran, combined with China’s growing economic and strategic presence, makes the province strategically important.

China has invested heavily in the region and operates the deep-water Gwadar Port on the Arabian Sea coast, a linchpin of the China Pakistan Economic Corridor and China’s broader Belt and Road Initiative.

The corridor is intended to connect China’s western Xinjiang region to the Arabian Sea. This will provide an alternative route to international markets, including in the Middle East and Africa.

Chinese workers and infrastructure in Balochistan have long been targets of militant organisations, including the Balochistan Liberation Army (BLA) and the BLF. The insurgents view Chinese involvement in the region as a form of neo-colonialism. They argue it facilitates the exploitation of Balochistan’s resources while excluding local communities from meaningful economic benefits.
"""


result = validate_article(
    title,
    summary,
    source_content,
)


print("\n========================================")
print("FINAL VALIDATION RESULT")
print("========================================")

print("Status:", result["status"])
print("Valid:", result["valid"])
print("Repair attempts:", result["attempts"])
print("Reason:", result["reason"])

print("\nFINAL SUMMARY:")
print(result["summary"])