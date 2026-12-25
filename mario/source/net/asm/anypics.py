from PIL import Image
g=Image.new('RGB',(3*390,2*366))
for i,n in enumerate(['start','0','1','2','3','end']): g.paste(Image.open(f'p_{n}.png').resize((384,360)),(i%3*390,i//3*366))
g.save('p.png')
