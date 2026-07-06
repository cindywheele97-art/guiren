import { Component } from 'react';
import { Row, Col, Divider, Popover, Card, } from 'antd';
import * as AstroConst from '../../constants/AstroConst';
import * as AstroText from '../../constants/AstroText';
import * as AstroHelper from './AstroHelper';
import { randomStr, } from '../../utils/helper';
import styles from '../../css/styles.less';

class AstroPredictPlanetSign extends Component{

	constructor(props) {
		super(props);
		this.state = {

		}
		this.genDom = this.genDom.bind(this);
	}


	genDom(chartObj){
		let doms = [];
		let planetsig = chartObj.predict.PlanetSign;
		for(let key in planetsig){
			let list = planetsig[key];
			let desc = list.map((item)=>{
				return (
					<li key={randomStr(8)}>{item}</li>
				)
			});
			let dom = (
				<Row key={key}>
					<Card title={AstroText.AstroMsg[key] + '（' + AstroText.AstroTxtMsg[key] + '）'} 
						bordered={true} 
						style={{
							fontFamily: AstroConst.AstroFont,
							background: AstroConst.AstroColor.Backgroud
						}}>
							<ul style={{fontFamily: AstroConst.NormalFont}}>
								{desc}
							</ul>
					</Card>
				</Row>
			);
			doms.push(dom);
		}
		return doms;
	}


	render(){
		let chart = this.props.value;
		let dom = this.genDom(chart);

		let height = this.props.height ? this.props.height : '100%';
		let style = {
			height: (height-130) + 'px',
			overflowY:'auto', 
			overflowX:'hidden',
		};

		return (
			<div className={styles.scrollbar} style={style}>
				{dom}
			</div>
		);
	}
}

export default AstroPredictPlanetSign;
