#let serif="Source Serif 4"
#let sans="Source Sans 3"
#let ink=rgb("#222325")
#let sub=rgb("#505357")
#let red=sub
#let blue=ink
#let hair=rgb("#aebbb7")
#let flame=rgb("#ff9767")
#let cream=rgb("#fff9ee")
#let back=rgb("#0e191d")
#let ss(body,size:9pt,col:ink,w:400)=text(font:sans,size:size,weight:w,fill:col,body)
#let tag(body,col:red)=text(font:sans,weight:600,fill:col,tracking:1.35pt,size:8.6pt,upper(body))
#let hairline()=line(length:100%,stroke:.45pt+hair)
#let art(name)=block(width:100%,above:14pt,below:10pt,image("atlas/"+name,width:100%))
#let cap(n,body)=block(width:100%,above:11pt,below:18pt)[
  #set par(leading:.72em,justify:false)
  #ss([#text(weight:600,fill:red)[#n #h(4pt)] #body],size:10.5pt,col:sub)]
#let sec(name,body)=[
  #tag(name)
  #v(12pt)
  #block(above:0pt,below:22pt)[#text(font:serif,size:23pt,weight:600,body)]
]
#let head(body)=block(above:26pt,below:13pt)[#ss(body,size:14pt,w:600)]
#let lead(body)=block(above:4pt,below:17pt)[#set par(leading:.78em,justify:false)
  #text(13.3pt,fill:blue,body)]
#let aside(title,body)=[
  #line(length:100%,stroke:.75pt+blue)
  #v(1pt)
  #tag(title,col:blue)
  #v(4pt)
  #set par(leading:.45em,justify:false)
  #ss(body,size:9.5pt,col:sub)
]
#let data(header,rows,scale:10.5pt)=block(above:14pt,below:7pt,width:100%)[
  #set text(font:sans,size:scale,number-type:"lining",number-width:"tabular")
  #table(columns:(auto,)+ (1fr,)*(header.len()-1),align:(x,y)=>if x==0 {left} else {right},stroke:none,
    inset:(x:4pt,y:6pt),
    table.hline(stroke:.85pt+ink),
    ..header.map(x=>text(weight:600,fill:blue,x)),table.hline(stroke:.5pt+hair),
    ..rows.map(row=>row.map(x=>[#x])+(table.hline(stroke:.32pt+hair),)).flatten())
]
#let refn(n)=super(text(font:sans,fill:blue,size:10pt,str(n)))
#set document(title:"Five buildings, one polygon | SaxonFootprints",author:"Albert Herrera")
#set text(font:serif,size:11.6pt,fill:ink,lang:"en",kerning:true)
#set par(leading:.59em,spacing:.76em,justify:true)
#set page(paper:"a4",margin:(x:19mm,y:18mm),fill:back)
#tag("SaxonFootprints",col:flame) #h(1fr) #tag("Remote sensing   /   Saxony",col:cream)
#v(15mm)
#text(size:42pt,fill:cream,tracking:-1.1pt,weight:600)[Five buildings,\ one polygon]
#v(4mm)
#text(size:16pt,fill:cream)[What an aerial image can tell us about\ the boundaries between buildings]
#place(top+center,dy:87mm,image("atlas/row.png",width:192mm))
#v(1fr)
#ss([Pirna, Germany  ·  The five cadastral footprints in orange appear in Figure 1.],col:cream,size:9.25pt)
#v(1.7mm)
#line(length:100%,stroke:.5pt+rgb("#6b7776"))
#v(1.5mm)
#text(size:15pt,fill:cream)[Albert Herrera] #h(1fr) #tag("December 2026",col:cream)
#pagebreak()
#set par(leading:.84em,spacing:1.65em,justify:false)
#set text(size:12pt,hyphenate:false)
#set page(fill:white,margin:(left:26mm,right:26mm,top:23mm,bottom:23mm),
 header:context [#ss([SaxonFootprints],col:sub,w:600,size:10pt) #h(1fr) #ss([Building extraction from aerial imagery],col:sub,size:10pt)],
 footer:context [#ss([Albert Herrera    /    Saxony, Germany],col:sub,size:10pt) #h(1fr) #ss(counter(page).display(),w:600,size:11pt)])
#sec("01   /   Abstract")[Why building 2 counted as a miss]
#lead[The second building from the north in Figure 1 occupies 209 m². The orange polygon covers all but 5 m² of it. We counted the building as a miss.]

The polygon continues down the street. By the time it closes, it takes in parts of four other buildings. Its overlap with building 2, measured as intersection over union (IoU), is just 0.294. An individual match required 0.50.

We trained a U-Net on 20 cm aerial photographs of Saxony, varying how close the training images came to the test streets. Across three pairs of runs, withholding nearby blocks raised mean pixel IoU from 0.610 to 0.619 on those streets. In Pirna and Seiffen, both outside the training area, it fell from 0.527 to 0.507. The direction of each difference varied with the seed.

We chose this street after scoring. In a separate check across both sites, between 50.6% and 77.5% of each model’s missed buildings lay at least halfway inside a single predicted polygon.

#v(4pt)
#art("case.svg")
#cap("Fig. 1")[Pirna, 19 March 2024. The cadastre divides the row east of the road into five units, numbered from north to south. Panel c shows polygon 1254 alone (E2, seed 42). Each panel covers 56 × 102 m, north up. Southwest corner 425,008 E, 5,646,968 N, ETRS89 / UTM 33N. Imagery and footprints from GeoSN.]

#pagebreak()
#sec("02   /   Study area")[Two squares of equal area]
In Pirna, the Elbe cuts across the southern part of the photograph. Most of the buildings lie on the streets to the north. Near Seiffen, the roads are easiest to trace by following the breaks in the forest. Each photograph covers 4 km². The first contains more than twenty times as many cadastral footprints as the second.

We set both photographs aside. The remaining eight tiles, four adjoining squares near Freiberg and four in Chemnitz, gave us 32 km² in which to train the network and test it on nearby streets.
#art("location.svg")
#cap("Fig. 2")[The study sites in Saxony. Teal squares locate the two groups of development tiles. Orange circles locate the two external tests. Symbols mark centres. The inset locates Saxony in Germany. Boundaries and rivers from Natural Earth, 1:10 million, projected in EPSG:25833.]
#grid(columns:(1fr,1fr),gutter:8pt,
  [#art("pirna.png") #ss([*a*   Pirna    /    11.79% building cover],w:600)],
  [#art("forest.png") #ss([*b*   Seiffen vicinity    /    0.35% building cover],w:600)])
#cap("Fig. 3")[Pirna and Seiffen at the same scale, looking west of north. For these views we draped the aerial photographs over GeoSN terrain and surface models and added LoD2 buildings in Blender. Heights are unexaggerated. The exposed edges illustrate the extent of each tile. The network received only the RGB photographs.]

#pagebreak()
#sec("03   /   Sampling")[How close was the nearest example?]
#lead[In one sample, a training window could end where a test window began. In the other, the shortest distance between their edges was 259.2 m.]

The Inria benchmark tests transfer by withholding whole cities~#refn(5). Our two external sites serve a similar purpose. Within Freiberg and Chemnitz we could also change the distance to the training data while keeping the same 128 test windows (33,554,432 pixels). We call the mixed sample E1 and the geographically separated sample E2.

#art("sampling.svg")
#cap("Fig. 4")[The orange cells mark the same test windows in each pair. The training sample changes around them. Each panel spans 4 × 4 km, north up. The cross separates the four source tiles. Each coloured cell measures 102.4 m on a side.]

#head[Drawing the sample]
Starting at the northwest corner of each 10,000 × 10,000 pixel tile, we cut 512 × 512 pixel windows. Nineteen fit along each axis. We left the last 272 rows and columns out of the development sample and kept them in the external tests.

In each city we drew 64 windows from one test tile and 96 from a separate validation tile, ranking windows by a SHA-256 hash of seed 42 and the window ID. Both training sets excluded the validation tiles, a 200 m margin and windows that shared building identifiers with validation.

E1 could use other windows in the test tiles. E2 extended the validation exclusions to those tiles too. We matched counts by city and building cover (zero, up to 10%, above 10%). Each set contained 610 windows. Buildings occupied 7.53% of E1 and 7.31% of E2.
#pagebreak()
#sec("03   /   Sampling")[A building can cross a sample boundary]
#head[The same roof in two windows]
A window boundary can cut through a building. The network can then train on one end of the roof and encounter the other end in the test image, even though the windows share no pixels.

We found 65 cadastral identifiers on both sides of the E1 training and test split. In E2 we found none. The nearest external test window lay over 30 km from training, and neither external site shared a training identifier.

The 200 m margin was a sampling decision. We did not estimate how far spatial autocorrelation persisted in these images~#refn(6)~#refn(7).

#head[What happens to the line between two buildings?]
In the middle panel of Figure 1, a fine line separates buildings 2 and 3. Converting the polygons to a binary mask removes that line. A pixel on either side belongs to the same class. A network that fills the entire row can therefore score well against the very labels we gave it.

Our U-Net~#refn(1) used a randomly initialised ResNet-18 encoder~#refn(2). Four decoder stages combined upsampled features with skip connections from the encoder. The final layer returned one logit per pixel. We weighted binary cross-entropy and soft Dice loss equally~#refn(3).

We scaled the RGB channels to the interval from −1 to 1. Only the training images underwent flips, quarter turns and slight colour changes. The E2 checkpoint for seed 42 occupies 57.4 MB.
#pagebreak()
#sec("04   /   Model and validation")[Choosing the epoch and the cutoff]
#art("learning.svg")
#cap("Fig. 5")[Training loss and validation IoU for E1 (teal) and E2 (rust). Solid, dashed and dotted lines correspond to seeds 42, 43 and 44. Dots mark the epochs we retained. We used the same cutoff of 0.50 throughout these comparisons.]
#data(("Run","Seed","Epochs","Best at","Val. IoU","Cutoff","Time (s)"),(
("E1",42,28,21,"0.632","0.50",600),("E2",42,29,22,"0.649","0.40",802),
("E1",43,28,21,"0.619","0.50",599),("E2",43,35,28,"0.670","0.50",790),
("E1",44,40,35,"0.640","0.40",901),("E2",44,19,12,"0.606","0.60",409)))
#cap("Table 1")[The best epoch gave the highest validation IoU at 0.50. We then selected the cutoff for each saved model on the same validation images. Times include startup and writing checkpoints.]
#head[Why the two choices differ]
For E2 with seed 42, validation IoU peaked at epoch 22. With the weights from that epoch fixed, lowering the cutoff to 0.40 raised validation IoU from 0.6488 to 0.6498. We compared 0.40, 0.50 and 0.60, favouring 0.50 in a tie. We fixed the cutoff and polygon settings before scoring the tests.

Each pair shared a seed for initialisation, shuffling and augmentation. We trained in batches of two with mixed precision and AdamW~#refn(4), starting at 0.0003 with cosine decay. Training ended after seven epochs without improvement or at epoch 40. An eight-window pilot and six runs took 4,116 s on a 6 GB RTX 3050 Laptop GPU.
#pagebreak()
#sec("05   /   Paired results")[The result depended on the seed]
#lead[With seed 42, E2 gained 9.77 points of external IoU. With seed 43 it lost 0.09 points. With seed 44 it lost 15.89.]

#art("differences.svg")
#cap("Fig. 6")[E2 minus E1 in percentage points, paired by seed. The left side favours E1, the right E2. The bottom panel counts individual buildings after polygon processing. Each seed contributes equally to the mean.]
#data(("Run","Seed","Internal","Pirna","Seiffen","Pooled","Precision","Recall","Dice"),(
("E1",42,".604",".477",".361",".474",".516",".853",".643"),
("E2",42,".652",".578",".372",".572",".694",".764",".728"),
("E1",43,".584",".543",".373",".539",".584",".874",".700"),
("E2",43,".639",".543",".371",".538",".636",".777",".700"),
("E1",44,".642",".574",".393",".569",".650",".821",".725"),
("E2",44,".565",".414",".284",".410",".486",".725",".582")))
#cap("Table 2")[The first four columns of scores give building IoU. Precision, recall and Dice use pooled external counts. The network saw each internal window in isolation. External scores come from overlapping windows.]

Pirna accounts for 97.1% of the reference building pixels. Correctly classified background drops out of IoU, so the forest gives Seiffen little weight in the pooled result. Mean IoU was 0.522 in Pirna and 0.359 in Seiffen.
#pagebreak()
#let site(title,id,key,stat,desc,corner)=[
  #sec(id,title)
  #grid(columns:(78mm,1fr),gutter:7mm,[
    #art(key+"_plan.svg")
  ],[
    #head[External tile  /  E2, seed 42]
    #desc
    #v(5pt)
    #stat
    #v(6pt)
    #set par(justify:false,leading:.75em)
    #ss([#text(fill:rgb("#006574"))[■]  Matched reference\ #text(fill:rgb("#ad4118"))[■]  Unmatched, at least half covered\ #text(fill:rgb("#4f4b49"))[■]  Unmatched, less than half covered],size:10pt)
  ])
  #cap(if key=="pirna" {"Fig. 7"} else {"Fig. 9"})[Each coloured shape is a cadastral footprint. For an unmatched building, the colour records how much of it fell inside the single prediction that covered the most ground within its boundary (page 11). The black frame locates the enlargement below.]
  #v(5pt)
  #art(key+"_crop.svg")
  #cap(if key=="pirna" {"Fig. 8"} else {"Fig. 10"})[The same 204.8 m square in three views. Panel b shows the processed outlines. Panel c shows pixel errors before polygon filtering, with excess in orange and omissions in blue. North is up. Southwest corner #corner, EPSG:25833. Imagery and footprints from GeoSN.]

]
#let tally(a,b,c)=ss([#text(17pt,fill:blue,weight:600)[#a] of #b matched\ #c],size:10pt)
#site([Pirna, along the Elbe],[06   /   Urban transfer],"pirna",
  tally("698","3,375","1,398 of 2,677 misses at least half covered"),
  [The row from Figure 1 is just east of the road in Figure 8. Across Pirna the network recovered 77.2% of building pixels. Only 20.7% of eligible buildings had an individual match.],

  [424,886.0 E, 5,646,898.2 N])
#pagebreak()
#site([A clearing near Seiffen],[07   /   Rural transfer],"forest",
  tally("32","162","23 of 130 misses at least half covered"),
  [The black frame encloses five footprints beside a road. Across the tile, buildings occupy 0.35% of the land. The model recovered 52.0% of their pixels and matched 19.8% of eligible buildings.],

  [388,683.0 E, 5,610,946.2 N])

#pagebreak()
#sec("07   /   Map interpretation")[Two ways to miss a building]
#head[Pirna, east of the road]
The long white outline in Figure 8b is hard to trace in the error map beside it. East of the road, one long outline crosses the short divisions between the five buildings. Most of the roof underneath it keeps its original colour in the error map. The model and the cadastre agree that those pixels belong to a building.

#head[The fringes along the roofs]
Farther west, several roofs have a blue strip along the north edge and an orange strip to the south. Moving an outline south by a few pixels would produce that pattern. Roof displacement in oblique imagery~#refn(8) and discrepancies between image and survey dates~#refn(9) complicate the comparison. Without surveyed control points we cannot tell how much of the offset to attribute to the model.
#head[Seiffen, west of the road]
The small rectangle at the top of Figure 10a occupies 91 m². Of the 2,280 pixel centres inside it, none reached the 0.40 cutoff. The highest score was 0.057. Farther down the same side of the road, the circle is almost the same size. Only 149 of its 2,333 pixels crossed the cutoff.

Both appear among Seiffen’s 130 unmatched buildings. The rectangle belongs to the 78 that had no overlap with a processed prediction. The circle belongs to the 29 that had some overlap but less than half in any one polygon. Only 23 reached half coverage.

In Pirna that last group was the largest, accounting for 1,398 of 2,677 misses. The two sites differ in building size, spacing and tree cover. We cannot isolate any one of those effects with one tile per site.
#pagebreak()
#sec("08   /   Exploratory analysis")[How much of the footprint was found?]
#lead[Of the 209.4 m² inside building 2, polygon 1254 covers 204.5 m². It also covers 486.7 m² outside the building.]

IoU counts that extra ground in the denominator. To find out how much of the building itself the model picked up, we divided the same overlap by the area of the reference footprint $R$. For each $R$, we kept the largest share covered by any one eligible prediction $P$.
#v(1mm)
#align(center)[#text(13pt)[$"IoU"(R,P) = ("area"(R ∩ P))/("area"(R ∪ P)) quad quad C(R) = max_P ("area"(R ∩ P))/("area"(R))$]]
#v(1mm)
For building 2, coverage is 97.7% and IoU is 0.294. The rectangle in Seiffen has zero coverage because no polygon overlaps it. A displaced or oversized outline can also yield high coverage, so this measure alone cannot identify a merger.

#let bar(label,a,b,c)=[
  #grid(columns:(51pt,1fr,36pt),gutter:6pt,align:horizon,
    ss(label,w:600),stack(dir:ltr,
      block(width:100%*a/(a+b+c),height:17pt,fill:rgb("#43545b"),align(center+horizon,ss(str(a),size:8.5pt,col:white))),
      block(width:100%*b/(a+b+c),height:17pt,fill:rgb("#e1ded1"),align(center+horizon,ss(str(b),size:8.5pt))),
      block(width:100%*c/(a+b+c),height:17pt,fill:rgb("#ad4118"),align(center+horizon,ss(str(c),size:8.5pt,col:white)))),
    ss(str(calc.round(100*c/(a+b+c),digits:1))+"%",col:ink,w:600))
  #v(3pt)]
#head[Coverage among missed buildings]
#v(3pt)
#ss([#text(fill:rgb("#43545b"))[■]  No overlap #h(14pt) #text(fill:rgb("#b7ad91"))[■]  Some, below half #h(14pt) #text(fill:rgb("#ad4118"))[■]  At least half covered])
#v(5pt)
#bar("E1   42",1009,356,1660)
#bar("E2   42",793,593,1421)
#bar("E1   43",306,350,2261)
#bar("E2   43",700,583,1629)
#bar("E1   44",608,481,1778)
#bar("E2   44",701,799,1534)
#cap("Fig. 11")[Each bar partitions one model’s misses among the same 3,537 eligible buildings. Counts are inside the bars. The percentage at right gives the share of misses at least half covered in that run.]

That share ranged from 50.6% to 77.5%. Every one of these buildings fell short of 0.50 IoU even with its best candidate. We calculated coverage after the evaluation and left the original matches unchanged.
#pagebreak()
#sec("09   /   Polygon evaluation")[Fewer false positives in every run]
#lead[Object F1 rose in all six runs. The number of matches held steady in four. E2 lost one match with seed 42 and two with seed 43.]

We traced polygons around groups of building pixels connected along their edges. The raw layer retains every group. For the final layer we discarded polygons smaller than 6 m² and tested topology-preserving simplification at 0 and 0.4 m. We chose the tolerance by validation object F1, breaking ties on mean matched IoU. Only E2 with seed 42 used 0.4 m.

#data(("Run","Seed","Raw F1","Final F1","TP","FP","FN","Splits","Merges"),(
("E1",42,".153",".181",512,1598,3025,98,441),
("E2",42,".236",".259",730,1378,2807,145,555),
("E1",43,".161",".196",620,2182,2917,112,544),
("E2",43,".203",".228",625,1330,2912,125,536),
("E1",44,".184",".228",670,1666,2867,125,546),
("E2",44,".151",".166",503,2030,3034,221,525)))
#cap("Table 3")[Counts after processing. TP denotes pairs, FP unmatched predictions and FN unmatched references. A split means several predictions overlap one reference. A merge means one prediction overlaps several references. A sliver of positive area is enough to count.]
#head[Which pairs count as matches?]
We excluded outlines touching the tile boundary on either side. For E2 with seed 42 this removed 63 references and 63 processed predictions. We retained the SpaceNet cutoff of IoU ≥ 0.50~#refn(10) and chose the largest possible set of one-to-one pairs. Among equally large sets we maximised total IoU, rounding pair scores to twelve decimals for assignment.

In E2 with seed 42, processing removed 553 false positives at a cost of one match. Object F1 rose from 0.236 to 0.259 because its denominator, the combined count of predictions and references, shrank faster than its numerator, twice the number of matches.

#pagebreak()
#sec("09   /   Matched geometry")[The buildings behind the averages]
#lead[The average distance between centroids was 1.58 m for the 730 pairs in E2 with seed 42. A building had to earn a match before we measured that distance.]
#data(("Run","Seed","Bias (m²)","MAE (m²)","Offset (m)","Mean IoU","Median IoU"),(
("E1",42,"+34.35","52.54","1.55",".684",".682"),
("E2",42,"+21.53","51.68","1.58",".691",".689"),
("E1",43,"+50.93","63.20","1.51",".687",".690"),
("E2",43,"+20.58","48.51","1.56",".693",".691"),
("E1",44,"+34.80","55.40","1.50",".699",".703"),
("E2",44,"+16.71","48.43","1.62",".671",".656")))
#cap("Table 4")[For matched pairs, bias is the mean signed area difference (prediction minus reference), MAE the mean absolute difference and offset the mean distance between centroids.]
#head[Small buildings seldom enter the table]
Of 1,407 footprints smaller than 50 m², only 70 contributed to the E2 averages for seed 42. The corresponding counts were 430 of 1,531 from 50 to under 200 m² and 230 of 599 at 200 m² or more. We grouped the footprints by area after scoring. All sizes were eligible.
#head[Returning to the row in Pirna]
None of the five buildings in Figure 1 enters any row of Table 4. We checked them against all six sets of predictions. The closest any model came to a match was 0.299 IoU, for building 2 in E2 with seed 44.

If we erase the four internal divisions and score polygon 1254 against the whole row, IoU is 0.738. This calculation changes the object we asked the model to find. We kept the five cadastral units separate in every reported score.
#pagebreak()
#sec("10   /   Discussion")[Where the four lines went]
The cadastre gives us four lines across the row in Pirna. We remove them when we make the training mask and put them back when we score the polygons. A prediction can follow the street frontage closely and still tell us very little about where one building ends and the next begins.

#head[Distance and the choice of streets]
Changing the training area did little for this row. Across the two external sites the effect was harder to pin down. E2 gained 9.77 points of IoU with the first seed and lost 15.89 with the last. Averaged over the three pairs, E2 lost 2.07 points of pixel IoU and gained 1.56 points of processed object F1.

Moving the training windows changed the streets the network saw. Two windows with the same building cover can contain a factory in one case and a row of houses in the other. We matched cover and city, leaving differences in roof material, height and layout uncontrolled. We also gave the external predictions overlapping views of each street while scoring each internal window in isolation.
#head[Keeping the boundaries in the training data]
Girard and colleagues~#refn(11) predict building edges as well as interiors, allowing adjacent buildings to share a boundary. We could retain the internal lines when preparing the labels and compare the two approaches on previously unseen rows of adjoining buildings. The test would be how often each method recovers the individual units at a given level of pixel IoU.

For the present maps, we would flag the row in Pirna for inspection. Replacing the five cadastral footprints with polygon 1254 would erase the four boundaries the survey records.

#pagebreak()
#sec("10   /   Software")[Inspecting a prediction in QGIS]
#image("figures/demo.png",width:100%)
#cap("Fig. 12")[A 102.4 m square in Freiberg. From left to right, the input image, the E2 score surface (seed 42) and the seven polygons retained after thresholding, filtering and simplification. The example comes from the development area.]
Look at the indentation in the lower edge of the top-left polygon. A narrow band of lower scores cuts into the yellow patch at the same spot in the centre panel. In QGIS, overlaying the score raster on the photograph lets a reviewer examine the roof at that point before editing the outline. The scores are uncalibrated. A value of 0.8 does not imply an 80% chance that the outline is correct.

We tested the Processing tools in QGIS 4.2.2 with a separate Python environment. The checks covered score generation, footprint extraction and evaluation, including a memory layer and a selection of features.
#head[Reproducing the external maps]
#ss([We moved a 512-pixel window in steps of 384 pixels and aligned the last window with each tile edge. We blended overlapping scores with positive weights that taper towards the edges and excluded invalid pixels. Processing took 504 s, of which 307 s went to inference.],size:11.5pt)

#ss([The analysis archive contains the split, training histories, six inference configurations, site counts and matches. The street and clearing checks are in street.csv and clearing.csv. The separate coverage analysis is in omissions.csv.],size:11.5pt)

#pagebreak()
#sec("11   /   Sources and reproducibility")[References]
#set par(leading:.76em,spacing:1em)
#let papers=json("../docs/references.json")
#for (i,p) in papers.enumerate(){
  block(width:100%,below:14pt,grid(columns:(20pt,1fr),ss(str(i+1),col:red,w:600,size:10pt),
  [#set par(justify:false)
  #text(11.5pt)[#text(weight:600)[#p.authors (#p.year).] #link(p.url,text(fill:blue,p.title))#h(4pt)#ss(p.location,size:10pt,col:sub)] ]))
}
#pagebreak()
#sec("11   /   Reproducibility")[Dates, labels and map sources]
#head[What the dates tell us]
GeoSN photographed Pirna on 19 March 2024, Freiberg on 6 April and Seiffen on 7 April. The Chemnitz photographs date to 20 April 2025. The statewide Hausumringe file bears the date 22 October 2026. A building could have changed between the flight and the release of the file. The release date gives us no survey date for an individual building.
#head[How the reference mask was made]
We kept the original grid and labelled a pixel as building if its centre fell inside the union of the cadastral footprints. We applied no minimum area to the reference layer. All ten source masks marked the entire tile as valid. An independent rasterisation of 110 windows reproduced the labels exactly.
#head[What the three-dimensional views show]
#ss([Quelle: GeoSN, #link("https://www.govdata.de/dl-de/by-2-0")[dl-de/by-2-0]. #link("https://www.geodaten.sachsen.de/downloadbereich-dop-4826.html")[DOP20 RGB], #link("https://www.geodaten.sachsen.de/downloadbereich-hausumringe-4174.html")[Hausumringe], #link("https://www.geodaten.sachsen.de/digitale-hoehenmodelle-3994.html")[DGM1, DOM1 and LoD2]. We cropped, rasterised and classified the source layers and draped the imagery over the relief. Boundaries and rivers from #link("https://www.naturalearthdata.com/")[Natural Earth]. Horizontal coordinates use EPSG:25833. LoD2 files specify EPSG:7837 for heights. The 2023 building model, 2022 and 2024 elevation surveys and 2024 photographs of the two test sites represent different dates. We simulated the lighting and tree crowns in Blender 5.1.2 and left the walls untextured. Orange marks the five reference footprints projected onto roof surfaces. No façade detail or tree inventory was measured.],size:11.5pt)

#v(5pt)
#ss([This technical manuscript has not undergone peer review. The literature review was narrative. For reference 7 we had access only to the publisher’s summary. Codex and Claude Code assisted with development and verification. Codex also assisted with the writing, maps and rendering.],size:11.5pt,col:sub)
